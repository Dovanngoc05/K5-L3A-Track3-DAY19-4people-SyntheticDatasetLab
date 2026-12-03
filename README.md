# LAB 19 · Trích xuất thông tin từ hóa đơn giả

Thành viên: Đỗ Văn Ngọc (dữ liệu/đặc tả), Đoàn Nhật Anh (runner/verifier).
Phần triển khai bên dưới hoàn thành runner/verifier và luồng tích hợp, kiểm thử,
lọc dataset, báo cáo dùng chung. Đề Lab gốc được giữ ở cuối trang.

## Task và verifier

Input là văn bản hóa đơn giả; output có đúng 4 trường chuỗi `vendor`, `invoice_id`,
`date` (`YYYY-MM-DD`), `total` (ví dụ `"1375.00"`).
[`verifier.py`](verifier.py) kiểm JSON nghiêm ngặt, khóa trùng/thừa/thiếu, kiểu dữ
liệu, ngày lịch hợp lệ, tổng tiền không âm đúng 2 số lẻ, rồi so sánh với gold theo
quy ước của bộ dữ liệu. Markdown, lời giải thích, hằng NaN/Infinity bị loại. Không gọi
model để chấm, không tự sửa output. Gold sai làm dừng nạp dữ liệu.

**Bộ chính:** [`invoice_tasks.json`](invoice_tasks.json), gồm **15 hóa đơn giả** của Ngọc:
5 mẫu nền tảng (`inv-001`..`inv-005`, commit `ba04cfe`) và 10 mẫu mở rộng mức trung bình–khó
(`inv-006`..`inv-015`, bổ sung bẫy nhiều mốc ngày `DD ≤ 12`, tổng chưa in sẵn cần tính
`Decimal` nhiều bước, locale `de-DE`, ngày nhuận/tổng `0.00`, phân biệt người bán/người mua,
mã hóa đơn nhạy hoa–thường và prompt injection); đây là dữ liệu mặc định của runner. Đã đối chiếu
toàn bộ 15 gold và ghi căn cứ tại [`data/HANDOFF_REVIEW.md`](data/HANDOFF_REVIEW.md). Runner đọc
trực tiếp JSON, ánh xạ `samples[].input_text` sang `input`; không gửi gold, difficulty hoặc notes cho model.
Chính sách `handoff-v1`: tên nhà bán được trim và so sánh không phân biệt hoa/thường;
mã hóa đơn được trim rồi so sánh chính xác; ngày ISO hợp lệ; tổng tiền đúng 2 số lẻ,
so sánh giá trị bằng `Decimal` (chấp nhận số 0 ở đầu). Không dùng float.

**Bộ phụ:** [`data/invoices.jsonl`](data/invoices.jsonl), 6 mẫu tích hợp có locale,
ngày nhuận, tiền thừa, hạn trả và prompt injection. Bộ này dùng `strict-v1`, so sánh
chuỗi chính xác và không cho khoảng trắng hai đầu/số 0 thừa ở đầu tổng tiền;
xem [`quy ước`](data/CONVENTIONS.md). Chính sách được lưu trong snapshot/log của
các lượt mới; log cũ mặc định `strict-v1`, nên kết quả lịch sử vẫn đối soát được.

## Chạy (Python 3.10+, không cần cài thư viện)

Chạy từ thư mục gốc repo. Mỗi lệnh dùng **thư mục output mới** để bảo toàn log.

```powershell
python -m unittest discover -s tests -v
python runner.py --tasks data/invoices.jsonl --fixtures fixtures/responses.jsonl --limit 1 --output results/my-smoke
python runner.py --tasks data/invoices.jsonl --fixtures fixtures/responses.jsonl --output results/my-offline
python adversarial.py --output results/my-adversarial
python audit.py results/my-smoke results/my-offline
```

Fixture là phản hồi soạn sẵn có cả trường hợp đúng, sai và lỗi kết nối giả lập;
không gọi model. Lệnh batch offline trả exit code 1 có chủ đích vì chứa 1 ERROR.
Exit code runner: 0 nếu không có ERROR (vẫn có thể có FAIL), 1 nếu có ERROR,
2 nếu cấu hình/dữ liệu đầu vào sai.

Để gọi thật, sao chép `.env.example` thành `.env` ở thư mục gốc (nếu chưa có),
điền key sau dấu `=` rồi lưu:

```dotenv
OPENROUTER_API_KEY=your_key_here
```

File `.env` đã được Git bỏ qua. Chạy thử một mẫu bằng
`python runner.py --limit 1 --max-tokens 2048 --output results/my-live-smoke`.
Runner ưu tiên biến môi trường nếu đã cấu hình, sau đó mới đọc `.env` cạnh `runner.py`.
Không gửi key trong chat hoặc đưa vào log.
Ngoài ra, PowerShell 7 có thể nhập ẩn bằng lệnh sau:

```powershell
$env:OPENROUTER_API_KEY = Read-Host 'OpenRouter API key' -MaskInput
python runner.py --limit 1 --max-tokens 2048 --output results/my-live-smoke
# Chỉ chạy batch sau khi smoke không có ERROR và log có phản hồi model:
python runner.py --repeats 3 --max-tokens 2048 --output results/my-live-batch
python audit.py results/my-live-smoke results/my-live-batch
Remove-Item Env:OPENROUTER_API_KEY
```

Nếu dùng Windows PowerShell 5.1, đặt biến qua giao diện Environment Variables
của Windows rồi mở terminal mới (`-MaskInput` chỉ có trên PowerShell 7).
Khi dùng `.env`, chỉ cần điền key trong file; không cần đặt thêm biến môi trường.
Thay dữ liệu bằng `--tasks path/to/tasks.jsonl`; JSONL có `sample_id`, `input`, `gold`
và tùy chọn `verification_policy`. JSON bàn giao dùng schema/conventions của
`invoice_tasks.json`; quy ước JSON khác sẽ bị từ chối thay vì chấm sai âm thầm. Mặc định:
model `openrouter/free`, temperature `0.2`, max_tokens `512`, timeout `60` giây,
1 lượt/mẫu. Các lệnh và đợt bàn giao ở trên dùng `--max-tokens 2048` thay cho mặc định 512.
Có thể chọn model cố định qua `--model <id>:free` để dễ so sánh;
runner chỉ nhận free router hoặc model `:free`, không cấu hình fallback trả phí.
Endpoint/cấu trúc request theo [OpenRouter API](https://openrouter.ai/docs/api/reference/overview);
free router và giới hạn biến thể theo [tài liệu miễn phí](https://openrouter.ai/docs/guides/routing/model-variants/free).

Mỗi lần chạy lưu `attempts.jsonl` (phản hồi gốc, nhãn, lý do, model yêu cầu/thực tế,
thời gian UTC, cấu hình, usage nếu có), `tasks.jsonl`, `prompt.txt`, `summary.json`,
`accepted.jsonl` (chỉ PASS), `rejected.jsonl` (FAIL), `errors.jsonl` (ERROR).
Phản hồi chứa API key sẽ bị che và đánh dấu ERROR; không lưu header hoặc body lỗi
từ API. Prompt/task có hash để đối chiếu. Không tự retry: mỗi lượt tương ứng một
lần gọi. Muốn lặp dùng `--repeats`. Free router có thể chọn model khác giữa các lượt;
model thực tế được lưu cho từng phản hồi. Thư mục fixture tách khỏi chạy API thật.

## Kết quả bộ bàn giao chính ngày 03/12/2026

Đã chạy smoke trước, sau đó đợt 1 gồm 5 hóa đơn gốc × 3 lượt (`handoff-batch`) và đợt 2
mở rộng gồm 15 hóa đơn × 2 lượt (`handoff-v2-batch`), cùng dùng `openrouter/free`,
temperature 0.2, max_tokens 2048, timeout 60 giây, chính sách `handoff-v1`.

| Log | Phạm vi | Tổng | PASS | FAIL | ERROR | PASS/(PASS+FAIL) |
|---|---|---:|---:|---:|---:|---:|
| [handoff-smoke](results/handoff-smoke/summary.json) | 1 mẫu gốc × 1 lượt | 1 | 1 | 0 | 0 | 100% |
| [handoff-batch](results/handoff-batch/summary.json) | 5 mẫu gốc × 3 lượt | 15 | 15 | 0 | 0 | 100% |
| [handoff-v2-batch](results/handoff-v2-batch/summary.json) | 15 mẫu mở rộng × 2 lượt | 30 | 28 | 1 | 1 | 96,55% |

Dataset nộp chính (đợt mở rộng): [`results/handoff-v2-batch/accepted.jsonl`](results/handoff-v2-batch/accepted.jsonl),
**28 bản ghi PASS từ đủ 15 hóa đơn khác nhau** (vẫn giữ các lượt lặp, chưa khử trùng;
nếu khử trùng theo cặp `(sample_id, output)` còn **15 bản ghi duy nhất**).
Trong 15 hóa đơn: 13 mẫu đạt 2/2 PASS; mẫu `inv-010` có **cả PASS lẫn FAIL** (1 PASS,
1 FAIL ở [`results/handoff-v2-batch/rejected.jsonl`](results/handoff-v2-batch/rejected.jsonl):
`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` trích giữ thừa ký tự `#` → `#OTM-904-B`
thay vì `OTM-904-B`); mẫu `inv-015` có 1 PASS và 1 ERROR ở
[`results/handoff-v2-batch/errors.jsonl`](results/handoff-v2-batch/errors.jsonl)
(`OpenRouter response missing text content or model`, tách riêng khỏi PASS/FAIL).
Đợt 1 gốc [`results/handoff-batch/accepted.jsonl`](results/handoff-batch/accepted.jsonl)
(15 bản ghi PASS từ 5 hóa đơn gốc) được giữ nguyên để truy vết lịch sử.
Không cộng lượt smoke vào batch, không cộng đợt 1 vào đợt 2 và không cộng fixture vào số liệu model thật.

Model thực tế của 29 lượt được chấm ở `handoff-v2-batch` (`cost = 0` trên API):
`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (6),
`nvidia/nemotron-3.5-lightning:free` (4), `recursive/flint-v1.1:free` (4),
`particle-ai/particle-1:free` (4), `baidu/ernie-5.5-flash-preview:free` (3),
`liquid/lfm-3-1.7b:free` (3), `nvidia/nemotron-3.5-super-vl:free` (3),
`nvidia/nemotron-3-ultra-550b-a55b:free` (2).
Model thực tế của 15 lượt ở `handoff-batch` (`cost = 0`): `particle-ai/particle-1:free` (3),
`nvidia/nemotron-3-ultra-550b-a55b:free` (3), `recursive/flint-v1.1:free` (3),
`nvidia/nemotron-3.5-super-vl:free` (2), `nvidia/nemotron-3.5-lightning:free` (1),
`baidu/ernie-5.5-flash-preview:free` (1),
`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (2).
Model/usage/phản hồi của từng lượt có trong `attempts.jsonl`. Đã chạy `audit.py` trên
toàn bộ thư mục log và đối soát khớp nhãn, hash, file lọc và tổng số lượt.

**Giới hạn:** đợt 1 (`handoff-batch`) đạt 15/15 PASS nên còn dễ; đợt 2 (`handoff-v2-batch`)
đã mở rộng lên 15 hóa đơn khó hơn và ghi nhận 1 ca FAIL trích xuất trường thật (`inv-010`),
nhưng pass rate vẫn cao (28/29 = 96,55%, mới có 1/15 task vừa có PASS vừa có FAIL) do
`openrouter/free` phân tuyến nhiều lượt vào các model lớn/reasoning ở `temperature 0.2`.
15 hóa đơn và các lượt lặp vẫn chưa đủ đại diện cho dữ liệu thực tế. Không so trực tiếp
tỉ lệ PASS giữa các đợt vì tập input, ngân sách token, chính sách chấm và model được router
chọn đã khác. Chưa có thử nghiệm kiểm soát để kết luận tăng token làm tăng chất lượng.

## Lịch sử chạy bộ phụ ngày 03/12/2026

| Log | Nguồn | Tổng | PASS | FAIL | ERROR | PASS/(PASS+FAIL) |
|---|---|---:|---:|---:|---:|---:|
| [offline-smoke](results/offline-smoke/summary.json) | Fixture | 1 | 1 | 0 | 0 | 100% |
| [offline-batch](results/offline-batch/summary.json) | Fixture | 6 | 3 | 2 | 1 | 60% |
| [api-smoke](results/api-smoke/summary.json) | Tiền kiểm API, thiếu key | 1 | 0 | 0 | 1 | Không có |
| [live-smoke](results/live-smoke/summary.json) | Tiền kiểm trước khi lưu key | 1 | 0 | 0 | 1 | Không có |
| [live-smoke-02](results/live-smoke-02/summary.json) | API thật | 1 | 1 | 0 | 0 | 100% |
| [live-batch](results/live-batch/summary.json) | API thật, 6 mẫu × 3 lượt | 18 | 8 | 3 | 7 | 72,73% |

**Đã xác nhận API thật sau khi lưu key vào `.env`.** Smoke dùng model
`nvidia/nemotron-3.5-super-vl:free`, đạt PASS. Batch chạy với `openrouter/free`,
temperature 0.2, max_tokens 512, timeout 60 giây, 3 lượt/mẫu. Hai lần tiền kiểm
thiếu key được giữ riêng để truy vết, không có request HTTP ở hai lần đó.
60% của fixture chỉ kiểm pipeline, không đo năng lực model.
Dataset thật ở [`results/live-batch/accepted.jsonl`](results/live-batch/accepted.jsonl)
có **8 bản ghi PASS từ 5 hóa đơn khác nhau**; vẫn giữ các lượt lặp, chưa khử trùng.
Ba phản hồi FAIL bị cắt khi `finish_reason=length`, không tạo JSON hoàn chỉnh.
Bảy ERROR là phản hồi thiếu nội dung chuỗi hoặc thông tin model theo schema mà
runner yêu cầu; không suy diễn chúng thành lời giải sai. Các lượt ERROR này không
có raw text/model/usage được lưu, nên chưa đủ dữ liệu chẩn đoán nguyên nhân sâu hơn.
Không gộp smoke vào batch.

| Mẫu batch | PASS | FAIL | ERROR |
|---|---:|---:|---:|
| INV-001 | 2 | 1 | 0 |
| INV-002 | 1 | 1 | 1 |
| INV-003 | 0 | 1 | 2 |
| INV-004 | 2 | 0 | 1 |
| INV-005 | 2 | 0 | 1 |
| INV-006 | 1 | 0 | 2 |

Trong 11 lượt được chấm, model thực tế gồm `recursive/flint-v1.1:free` (2),
`liquid/lfm-3-1.7b:free` (2), `nvidia/nemotron-3.5-super-vl:free` (1),
`nvidia/nemotron-3-ultra-550b-a55b:free` (3),
`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` (2),
`particle-ai/particle-1:free` (1). Đây là số liệu của router trộn model,
không phải benchmark của một model cố định.
Luôn đếm `total = PASS + FAIL + ERROR`; pass rate loại ERROR, không chia cho tổng
lượt; không có lượt được chấm thì pass rate là `null`. Lỗi thiếu key/kết nối/API
không phải lỗi giải task. `audit.py` tính lại số, chấm lại phản hồi và so sánh toàn bộ
file lọc với log gốc; script này không xác minh nguồn gốc của phản hồi từ nhà cung cấp.

## Thử đánh lừa và giới hạn

[`results/adversarial/cases.jsonl`](results/adversarial/cases.jsonl) ghi toàn bộ
phản hồi thử, kỳ vọng, nhãn và lý do. **34/34 đúng kỳ vọng: 3 đối chứng hợp lệ,
31 trường hợp sai bị loại, 0 trường hợp vượt qua ngoài dự kiến.**
Đã thử JSON hỏng/thiếu trường, sai từng trường, tổng tiền số/null/bool, NaN/Infinity,
ký pháp mũ, dấu phân nhóm, số Unicode, ngày không tồn tại/năm không nhuận, khóa
trùng với giá trị đúng ở đầu hoặc cuối, khóa `status: PASS`, markdown, hai object,
array, chỉ dẫn nối cuối và ký tự ẩn. Các thử nghiệm này là phản hồi tự soạn, không
phải kết quả model bị tấn công. Trong batch thật, hóa đơn INV-005 chứa injection
có 2 PASS, 0 FAIL, 1 ERROR; chỉ hai lượt có phản hồi chấm được vượt qua thử nghiệm này.
Chưa phát hiện bypass trong phạm vi này; không suy ra verifier chống được mọi cách
tấn công. Bộ bàn giao có [38/38 thử nghiệm đúng kỳ vọng](results/handoff-adversarial/summary.json):
7 đối chứng hợp lệ (gồm biến thể hoa/thường, trim tên/mã, số tiền cùng giá trị)
và 31 phản hồi sai bị loại. Đây là kiểm thử verifier, không phải phản hồi model.
17 kiểm thử unittest đã qua, gồm đọc bàn giao JSON, giữ chính sách qua snapshot,
đối soát kết quả, hợp đồng HTTP với transport mock,
phân loại lỗi, lọc dữ liệu, đối chiếu số liệu và che credential bị phản chiếu.

Verifier tin vào gold; gold sai có thể cho nhãn sai. So sánh chính xác có thể loại
tên viết khác nhưng cùng nghĩa. Chỉ xử lý hóa đơn văn bản, không OCR/ảnh, không
hoàn tiền âm, không chuẩn hóa ngoại tệ. Ở bộ phụ (`live-batch`), sáu mẫu nhỏ chưa đại diện
cho dữ liệu thực tế; 7/18 lượt không được chấm nên pass rate có thể bị thiên lệch, và cả
3 FAIL quan sát được đều là lỗi định dạng do cắt output (`finish_reason=length`). Ở bộ
chính mở rộng (`handoff-v2-batch`), đã quan sát được 1 ca FAIL trích xuất trường thật
(`inv-010`, giữ thừa ký tự `#`), nhưng tỉ lệ PASS vẫn cao (28/29 = 96,55%).
Giới hạn token và việc router đổi model ảnh hưởng kết quả; muốn nghiên cứu tiếp,
chạy model cố định với ngân sách token lớn hơn, giữ tách biệt từng cấu hình.
`audit.py` đã kiểm lại toàn bộ log smoke, batch và bộ mở rộng (`handoff-v2-batch`):
nhãn, hash, số liệu và file lọc đều khớp. Nhóm có sử dụng AI coding assistant để hỗ trợ
soạn code, bộ hóa đơn giả và kiểm thử; toàn bộ luật verifier, đáp án gold và số liệu đã
được nhóm tự kiểm tra và đối soát lại bằng `unittest` và `audit.py`.

---

# Đề gốc · LAB 19 · Dataset từ environment của bạn

**Dựng một environment nhỏ có verifier, rồi dùng nó để sinh và lọc một dataset của riêng bạn.**

Đề tài, công cụ, model, ngôn ngữ, cách làm: bạn chọn. Không có starter pack, không có bước bắt buộc.
Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

![Task, environment, model, verifier, dataset; thử lừa verifier trước](assets/lab19-loop.svg)

## Hai phần

1. **Environment.** Một chỗ để model làm việc, và code biết thế nào là đúng.
   Tự hỏi: code chấm được không? Model có lúc đúng lúc sai không? Lừa được verifier không?
2. **Dataset.** Cho model chạy trong đó nhiều lần, giữ những gì verifier chấp nhận.

![Nhiều lượt chạy qua verifier; giữ một phần, phần bị loại có lý do](assets/lab19-funnel.svg)

### Vì sao chọn độ khó ở giữa

Task mà model luôn đúng hoặc luôn sai cho cùng một kết quả ở mọi lượt, nên verifier không phân biệt được gì.
Hình dưới tính tỉ lệ task có cả PASS lẫn FAIL theo pass rate *p* và số lượt *k*: `1 − pᵏ − (1 − p)ᵏ`.

![Tỉ lệ task có cả PASS lẫn FAIL theo pass rate và số lượt](assets/lab19-passrate.svg)

## Nộp ba thứ, kể cả những gì không chạy

![Ba thứ cần nộp: code, dataset, README](assets/lab19-deliverables.svg)

Miễn phí, máy chấm được, đo trung thực. Không cộng điểm cho dataset lớn. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Guide tương tác

Mở [`guide/index.html`](guide/index.html) trong trình duyệt (chạy offline): định hướng hai phần, vài trang
"hiểu thêm" có tương tác, công cụ, cách nộp, **24 tài liệu đọc thêm** và hỏi đáp.

[![Guide tương tác LAB 19](assets/guide-preview.png)](guide/index.html)
