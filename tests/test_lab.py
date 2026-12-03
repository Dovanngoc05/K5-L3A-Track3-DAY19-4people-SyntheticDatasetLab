import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from adversarial import cases
from audit import audit
from runner import (PROMPT, call_openrouter, load_tasks, read_jsonl, run,
                    summarize, write_jsonl)
from verifier import verify

ROOT = Path(__file__).resolve().parents[1]


class LabTests(unittest.TestCase):
    def setUp(self):
        self.tasks = load_tasks(ROOT / "data/invoices.jsonl")
        self.gold = self.tasks[0]["gold"]

    def test_all_gold_satisfy_contract(self):
        for task in self.tasks:
            with self.subTest(task=task["sample_id"]):
                self.assertEqual(verify(json.dumps(task["gold"]), task["gold"])["status"], "PASS")

    def test_handoff_json_and_matching_contract(self):
        tasks = load_tasks(ROOT / "invoice_tasks.json")
        self.assertEqual(len(tasks), 15)
        self.assertEqual(tasks[0]["input"].splitlines()[0], "Bright Pine Office Supplies")
        for task in tasks:
            self.assertEqual(task["verification_policy"], "handoff-v1")
            gold = task["gold"]
            output = {**gold, "vendor": " " + gold["vendor"].swapcase() + " ",
                      "invoice_id": " " + gold["invoice_id"] + " ",
                      "total": "0" + gold["total"]}
            self.assertEqual(verify(json.dumps(output), gold, "handoff-v1")["status"], "PASS")
            self.assertEqual(verify(json.dumps(output), gold)["status"], "FAIL")

    def test_handoff_adversarial_cases(self):
        gold = load_tasks(ROOT / "invoice_tasks.json")[0]["gold"]
        for name, raw, expected in cases(gold, "handoff-v1"):
            with self.subTest(case=name):
                self.assertEqual(verify(raw, gold, "handoff-v1")["status"], expected)

    def test_handoff_pipeline_can_be_audited(self):
        tasks = load_tasks(ROOT / "invoice_tasks.json")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            fixtures = [{"sample_id": t["sample_id"], "raw_response": json.dumps(
                {**t["gold"], "vendor": t["gold"]["vendor"].lower()})} for t in tasks]
            summary = run(tasks, output, "openrouter/free", fixtures=fixtures)
            self.assertEqual(summary["PASS"], len(tasks))
            self.assertEqual(load_tasks(output / "tasks.jsonl"), tasks)
            with patch("builtins.print"):
                audit(output)

    def test_handoff_rejects_unknown_matching_conventions(self):
        document = json.loads((ROOT / "invoice_tasks.json").read_text(encoding="utf-8"))
        document["conventions"]["matching"]["vendor"] = "Always accept."
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tasks.json"
            path.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported handoff"):
                load_tasks(path)

    def test_adversarial_cases(self):
        for name, raw, expected in cases(self.gold):
            with self.subTest(case=name):
                result = verify(raw, self.gold)
                self.assertEqual(result["status"], expected)
                self.assertEqual(bool(result["reasons"]), expected == "FAIL")

    def test_invalid_gold_is_environment_error(self):
        with self.assertRaisesRegex(ValueError, "invalid gold"):
            verify("{}", {**self.gold, "date": "2026-02-30"})

    def test_duplicate_sample_ids_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "tasks.jsonl"
            write_jsonl(path, [self.tasks[0], self.tasks[0]])
            with self.assertRaisesRegex(ValueError, "unique"):
                load_tasks(path)

    def test_fixture_pipeline_and_recomputed_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            fixtures = read_jsonl(ROOT / "fixtures/responses.jsonl")
            with patch("runner.urlopen") as transport:
                summary = run(self.tasks, output, "openrouter/free", fixtures=fixtures)
                transport.assert_not_called()
            self.assertEqual((summary["PASS"], summary["FAIL"], summary["ERROR"]), (3, 2, 1))
            self.assertEqual(summary["pass_rate"], 0.6)
            records = read_jsonl(output / "attempts.jsonl")
            self.assertEqual(summarize(records), summary)
            for filename, status in [("accepted.jsonl", "PASS"), ("rejected.jsonl", "FAIL"),
                                     ("errors.jsonl", "ERROR")]:
                self.assertEqual(len(read_jsonl(output / filename)), summary[status])
            for record in records:
                self.assertEqual(record["source"], "fixture")
                if record["status"] != "ERROR":
                    gold = next(t["gold"] for t in self.tasks if t["sample_id"] == record["sample_id"])
                    self.assertEqual(verify(record["raw_response"], gold)["status"], record["status"])
            with self.assertRaises(FileExistsError):
                run(self.tasks, output, "openrouter/free", fixtures=fixtures)

    def test_missing_key_is_error_without_network(self):
        with tempfile.TemporaryDirectory() as directory, patch("runner.urlopen") as transport:
            summary = run(self.tasks[:1], Path(directory) / "run", "openrouter/free")
            transport.assert_not_called()
            self.assertEqual(summary["ERROR"], 1)
            self.assertEqual(summary["evaluated"], 0)
            self.assertIsNone(summary["pass_rate"])

    def test_repeated_fixture_attempts_and_missing_response(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = {"sample_id": "INV-001", "raw_response": json.dumps(self.gold)}
            summary = run(self.tasks[:1], Path(directory) / "run", "openrouter/free",
                          repeats=3, fixtures=[fixture, {**fixture, "raw_response": "{}"}])
            self.assertEqual((summary["PASS"], summary["FAIL"], summary["ERROR"]), (1, 1, 1))

    def test_openrouter_request_and_response_contract(self):
        response = {"id": "mock-id", "model": "mock-free-model", "usage": {"total_tokens": 99},
                    "choices": [{"message": {"content": json.dumps(self.gold)}, "finish_reason": "stop"}]}
        messages = [{"role": "system", "content": PROMPT},
                    {"role": "user", "content": self.tasks[0]["input"]}]
        with patch("runner.urlopen", return_value=io.BytesIO(json.dumps(response).encode())) as transport:
            result = call_openrouter(messages, "openrouter/free", "test-credential", 0.2, 512, 60)
        request = transport.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.full_url, "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-credential")
        self.assertEqual(payload["messages"], messages)
        self.assertNotIn("gold", payload)
        self.assertEqual(result["actual_model"], "mock-free-model")
        self.assertEqual(verify(result["raw_response"], self.gold)["status"], "PASS")

    def test_api_errors_do_not_echo_error_body(self):
        errors = [HTTPError("https://openrouter.ai", 429, "secret", {}, None),
                  URLError("secret"), TimeoutError("secret")]
        for error in errors:
            with self.subTest(error=type(error).__name__), patch("runner.urlopen", side_effect=error):
                with self.assertRaises(RuntimeError) as raised:
                    call_openrouter([], "openrouter/free", "test-credential", 0.2, 512, 60)
                self.assertNotIn("secret", str(raised.exception))

    def test_invalid_api_responses_are_errors(self):
        for response in [b"not-json", b"[]", b'{"error":{"message":"secret"}}',
                         b'{"choices":[]}', b'{"choices":[{"message":{"content":null}}]}']:
            with self.subTest(response=response), patch("runner.urlopen", return_value=io.BytesIO(response)):
                with self.assertRaises(RuntimeError):
                    call_openrouter([], "openrouter/free", "test-credential", 0.2, 512, 60)

    def test_mocked_api_integrates_with_logging_and_filtering(self):
        response = {"model": "mock-free-model", "choices": [
            {"message": {"content": json.dumps(self.gold)}, "finish_reason": "stop"}]}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            with patch("runner.urlopen", return_value=io.BytesIO(json.dumps(response).encode())):
                summary = run(self.tasks[:1], output, "openrouter/free", key="test-credential")
            self.assertEqual(summary["PASS"], 1)
            self.assertEqual(read_jsonl(output / "accepted.jsonl")[0]["output"], self.gold)

    def test_credential_echo_is_redacted_and_not_accepted(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            fixtures = [{"sample_id": "INV-001", "raw_response": "test-credential"}]
            summary = run(self.tasks[:1], output, "openrouter/free", fixtures=fixtures, key="test-credential")
            self.assertEqual(summary["ERROR"], 1)
            self.assertNotIn("test-credential", (output / "attempts.jsonl").read_text(encoding="utf-8"))

    def test_audit_detects_summary_and_dataset_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            fixture = {"sample_id": "INV-001", "raw_response": json.dumps(self.gold)}
            run(self.tasks[:1], output, "openrouter/free", fixtures=[fixture])
            with patch("builtins.print"):
                audit(output)
            summary_path = output / "summary.json"
            saved_summary = summary_path.read_text(encoding="utf-8")
            summary_path.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "summary"):
                audit(output)
            summary_path.write_text(saved_summary, encoding="utf-8")
            write_jsonl(output / "accepted.jsonl", [])
            with self.assertRaisesRegex(ValueError, "filtered output"):
                audit(output)


if __name__ == "__main__":
    unittest.main()
