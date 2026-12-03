# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): 4people
- Lớp: `L3A` 
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): [https://github.com/Dovanngoc05/K5-L3A-Track3-DAY19-4people-SyntheticDatasetLab](https://github.com/Dovanngoc05/K5-L3A-Track3-DAY19-4people-SyntheticDatasetLab)
- Task nhóm chọn: Trích xuất 4 trường có cấu trúc (`vendor`, `invoice_id`, `date`, `total`) từ văn bản hóa đơn USD giả lập, chấm tự động bằng verifier deterministic (`handoff-v1` & `strict-v1`) và sinh/lọc dataset qua OpenRouter Free Tier.

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Đỗ Văn Ngọc | `2A202603391` | Environment & đặc tả bộ task hóa đơn giả, mở rộng độ khó, chạy đợt dataset mở rộng và hoàn thiện README |
|   2 | Đoàn Nhật Anh | `2A202603408` | Verifier, kiểm thử adversarial, runner OpenRouter, bộ phụ tích hợp, công cụ audit, chạy dataset và soạn README |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## DoVanNgoc-2A202603391

### Phần việc phụ trách

Phần 1 (xây dựng bộ task hóa đơn giả, quy ước chuẩn hóa và đáp án chuẩn `gold`) và Phần 2 (mở rộng bộ hóa đơn mức trung bình–khó, chạy đợt sinh & lọc `handoff-v2-batch`, cập nhật đối chiếu và `README.md`).  
Các file chính: `invoice_tasks.json`, `data/HANDOFF_REVIEW.md`, `tests/test_lab.py` (cập nhật kiểm thử cho 15 mẫu), `results/handoff-v2-batch/`, `README.md`.

### Đóng góp cụ thể

- Thiết kế 5 hóa đơn USD giả nền tảng (`inv-001`..`inv-005`) cùng quy ước chuẩn hóa (`DD/MM/YYYY` → `YYYY-MM-DD`, tổng USD 2 chữ số lẻ, chính sách đối chiếu `handoff-v1`).
- Mở rộng thêm 10 hóa đơn mức trung bình–khó (`inv-006`..`inv-015`) nhằm đưa task về vùng độ khó có cả `PASS` và `FAIL`: nhiều mốc ngày `DD ≤ 12` (order/issue/due), tổng chưa in sẵn đòi hỏi tính toán `Decimal` nhiều bước (line items, discount, tax, deposit), locale `de-DE` trên hóa đơn USD, ngày nhuận `29/02/2024` & tổng `0.00`, phân biệt người bán/người mua, mã hóa đơn nhạy hoa–thường dễ nhầm (`0/O`, `1/l`), bản nháp/bản cuối và prompt injection ẩn trong ghi chú.
- Đối chiếu thủ công và tự động bằng `Decimal` + `verifier.py` đảm bảo 15/15 `gold` đều đạt `PASS`.
- Chạy đợt mở rộng `results/handoff-v2-batch` (15 mẫu × 2 lượt = 30 lượt trên `openrouter/free`, `temperature 0.2`, `max_tokens 2048`): giữ **28 lượt `PASS`** (15 cặp `(sample_id, output)` duy nhất, phủ đủ 15/15 hóa đơn), loại **1 lượt `FAIL`** thật tại `inv-010` lượt 2 (`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` giữ thừa ký tự `#` → `#OTM-904-B` thay vì `OTM-904-B`), tách riêng **1 lượt `ERROR`** tại `inv-015` lượt 2 (`OpenRouter response missing text content or model`); `pass_rate = 28/29 ≈ 96,55%`, `cost = 0`.
- Có sử dụng AI coding assistant để hỗ trợ soạn mẫu mở rộng, rà soát tài liệu và kiểm thử (đã ghi rõ trong `README.md`); toàn bộ đáp án `gold`, phép tính và số liệu đều được kiểm tra lại bằng `unittest` và `audit.py`.

### Bằng chứng

- Commit `ba04cfe` (5 hóa đơn nền tảng trong `invoice_tasks.json`) và commit `aa39875` (bổ sung 10 hóa đơn khó + `results/handoff-v2-batch/` + cập nhật `README.md`).
- File dữ liệu & kết quả: `invoice_tasks.json`, `data/HANDOFF_REVIEW.md`, `results/handoff-v2-batch/summary.json`, `results/handoff-v2-batch/accepted.jsonl`, `results/handoff-v2-batch/rejected.jsonl`, `results/handoff-v2-batch/errors.jsonl`.
- Lệnh người khác chạy để tính lại:
  ```powershell
  python -m unittest discover -s tests -v
  python audit.py results/handoff-v2-batch
  ```

## DoanNhatAnh-2A202603408

### Phần việc phụ trách

Phần 1 (xây dựng `verifier.py`, bộ kiểm thử tự đánh lừa `adversarial.py`, bộ phụ `data/invoices.jsonl`, 17 unit test tại `tests/test_lab.py`) và Phần 2 (xây dựng `runner.py` gọi OpenRouter Free Tier, công cụ đối soát độc lập `audit.py`, chạy các đợt `handoff-smoke`, `handoff-batch`, `live-smoke-02`, `live-batch`, `offline-*`, và soạn `README.md`).

### Đóng góp cụ thể

- Xây dựng `verifier.py` chấm deterministic bằng Python chuẩn và `Decimal` (không gọi LLM, không dùng `float`), hỗ trợ 2 chính sách `handoff-v1` và `strict-v1`; kiểm tra JSON nghiêm ngặt, khóa trùng/thiếu/thừa, kiểu chuỗi, ngày lịch hợp lệ, tổng tiền không âm đúng 2 số lẻ; loại markdown, lời giải thích và hằng `NaN`/`Infinity`.
- Xây dựng và chạy bộ kiểm thử tự đánh lừa `adversarial.py` gồm JSON hỏng, khóa trùng, khóa `status: PASS`, nhiều object/array, markdown, ký pháp mũ, dấu phân nhóm, số Unicode, ngày không tồn tại/không nhuận, chỉ dẫn nối cuối và ký tự ẩn: đạt **34/34** đúng kỳ vọng ở `strict-v1` (3 đối chứng hợp lệ, 31 ca tấn công bị loại, 0 bypass) và **38/38** ở `handoff-v1` (7 đối chứng hợp lệ, 31 ca tấn công bị loại, 0 bypass).
- Xây dựng `runner.py` (chỉ dùng `openrouter/free` hoặc model `:free`, đọc key từ env/`.env`, che credential nếu phản chiếu, lưu đủ `attempts`/`accepted`/`rejected`/`errors`/`summary`/`tasks`/`prompt` kèm hash) và `audit.py` (chấm lại phản hồi và đối chiếu toàn bộ số liệu không cần gọi API).
- Chạy đợt chính ban đầu `results/handoff-batch` (5 mẫu × 3 lượt = **15/15 PASS**, 0 FAIL, 0 ERROR) và bộ phụ `results/live-batch` (6 mẫu × 3 lượt = **18 lượt**: **8 PASS**, **3 FAIL** do cắt output khi `finish_reason=length`, **7 ERROR** do phản hồi API thiếu nội dung/model; pass rate loại ERROR = `8/11 ≈ 72,73%`).
- Có sử dụng AI coding assistant trong quá trình lập trình và kiểm thử (đã ghi rõ trong `README.md`).

### Bằng chứng

- Commit `cee00ad` (`Complete invoice extraction lab with handoff integration and verified datasets`).
- File code & kết quả: `verifier.py`, `runner.py`, `adversarial.py`, `audit.py`, `tests/test_lab.py`, `data/CONVENTIONS.md`, `data/HANDOFF_REVIEW.md`, `results/adversarial/summary.json`, `results/handoff-adversarial/summary.json`, `results/handoff-batch/summary.json`, `results/live-batch/summary.json`.
- Lệnh người khác chạy để tính lại:
  ```powershell
  python -m unittest discover -s tests -v
  python adversarial.py --output results/my-adversarial
  python audit.py results/handoff-smoke results/handoff-batch results/live-smoke-02 results/live-batch results/offline-smoke results/offline-batch
  ```
