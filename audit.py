"""Recheck saved verdicts, filtered datasets and counts without making API calls."""

import argparse
import hashlib
import json
from pathlib import Path

from runner import load_tasks, read_jsonl, summarize
from verifier import strict_loads, verify


def audit(directory):
    directory = Path(directory)
    tasks = {t["sample_id"]: t for t in load_tasks(directory / "tasks.jsonl")}
    records = read_jsonl(directory / "attempts.jsonl")
    prompt_hash = hashlib.sha256((directory / "prompt.txt").read_text(encoding="utf-8").rstrip("\n").encode()).hexdigest()
    seen = set()
    for record in records:
        identity = (record["sample_id"], record["attempt"])
        if identity in seen:
            raise ValueError(f"duplicate attempt: {identity}")
        seen.add(identity)
        task = tasks[record["sample_id"]]
        task_hash = hashlib.sha256(json.dumps(task, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if record["task_sha256"] != task_hash or record["prompt_sha256"] != prompt_hash:
            raise ValueError(f"input/prompt hash mismatch: {identity}")
        if record["status"] != "ERROR":
            policy = task.get("verification_policy", "strict-v1")
            if record.get("verification_policy", "strict-v1") != policy:
                raise ValueError(f"verification policy mismatch: {identity}")
            verdict = verify(record["raw_response"], task["gold"], policy)
            if any(record[key] != verdict[key] for key in ("status", "reasons")):
                raise ValueError(f"verifier mismatch: {identity}")
    expected_accepted = [
        {"sample_id": r["sample_id"], "attempt": r["attempt"], "source": r["source"],
         "model": r["actual_model"], "input": tasks[r["sample_id"]]["input"],
         "output": strict_loads(r["raw_response"])}
        for r in records if r["status"] == "PASS"]
    expected_files = {"accepted.jsonl": expected_accepted,
                      "rejected.jsonl": [r for r in records if r["status"] == "FAIL"],
                      "errors.jsonl": [r for r in records if r["status"] == "ERROR"]}
    for filename, expected in expected_files.items():
        if read_jsonl(directory / filename) != expected:
            raise ValueError(f"filtered output mismatch: {filename}")
    summary = summarize(records)
    if json.loads((directory / "summary.json").read_text(encoding="utf-8")) != summary:
        raise ValueError("summary does not match attempts")
    print(f"{directory}: OK {json.dumps(summary)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", nargs="+")
    args = parser.parse_args()
    for directory in args.directories:
        audit(directory)
