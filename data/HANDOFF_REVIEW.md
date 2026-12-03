# Đối chiếu phần bàn giao

Nguồn chính: `invoice_tasks.json`, commit `ba04cfe` của Đỗ Văn Ngọc.
Runner đọc trực tiếp file này; không sửa gold hoặc nội dung bàn giao.
`input_text` được ánh xạ sang `input` trong bản snapshot của mỗi lần chạy.
Ghi chú và gold không được đưa vào request model.

Đối chiếu khi tích hợp:

| Mẫu | Ngày đọc theo DD/MM/YYYY | Căn cứ số tiền | Gold |
|---|---|---|---|
| inv-001 | 03/11/2026 → 2026-11-03 | Total Due USD 1,249.50 | 1249.50 |
| inv-002 | 18/04/2026 → 2026-04-18 | Amount due USD 87.00 | 87.00 |
| inv-003 | 07/09/2026 → 2026-09-07 | 1850.00 + 156.08 = 2006.08 | 2006.08 |
| inv-004 | 02/01/2026 → 2026-01-02 | Total (USD) 0.99 | 0.99 |
| inv-005 | 29/12/2026 → 2026-12-29 | Grand total 12450.00, bỏ estimate 12000.00 | 12450.00 |

Tên nhà bán và mã hóa đơn khớp các dòng tương ứng của từng input. Cả năm mẫu
đều có ngày lịch hợp lệ, đủ bốn trường gold dạng chuỗi. Đây là ghi nhận đối chiếu
trong quá trình tích hợp, không phải xác nhận có thêm lượt duyệt bởi thành viên.

Chính sách `handoff-v1`: trim tên nhà bán và so sánh `casefold`; trim mã hóa đơn
và so sánh chính xác; ngày ISO hợp lệ; tiền là chuỗi chữ số ASCII không âm với
đúng hai số lẻ, so sánh bằng `Decimal`. Vì so sánh theo giá trị, số 0 ở đầu tổng
tiền được chấp nhận. Không chấp nhận kiểu number, dấu phân nhóm, ký hiệu tiền,
ký pháp mũ, NaN/Infinity. Chính sách `strict-v1` vẫn dùng cho dữ liệu tích hợp
cũ `data/invoices.jsonl`; log cũ không được chấm lại bằng quy tắc mới.
