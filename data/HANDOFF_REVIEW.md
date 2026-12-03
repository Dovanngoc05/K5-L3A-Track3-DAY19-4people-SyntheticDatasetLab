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
| inv-006 | 08/05/2026 → 2026-05-08 (bỏ order 04/05, due 07/06) | 1420.00 + 35.50 + 116.44 = 1571.94 | 1571.94 |
| inv-007 | 09/03/2026 → 2026-03-09 | (144.75 + 239.00) - 38.37 + 27.63 - 100.00 = 273.01 | 273.01 |
| inv-008 | 12/07/2026 → 2026-07-12 (bỏ prev 01/06, due 11/08) | 2450.00 + 175.25 = 2625.25 (bỏ prompt injection) | 2625.25 |
| inv-009 | 29/02/2024 → 2024-02-29 (ngày nhuận) | 312.40 - 312.40 = 0.00 (bỏ hóa đơn cũ 45.00) | 0.00 |
| inv-010 | 06/10/2026 → 2026-10-06 (bỏ quote 01/10) | 3890.00 + 311.20 = 4201.20 (bỏ quote/tiền đưa/tiền thừa) | 4201.20 |
| inv-011 | 11/01/2026 → 2026-01-11 (bỏ kỳ dịch vụ) | Locale de-DE: 980,00 + 70,50 = 1.050,50 → 1050.50 | 1050.50 |
| inv-012 | 05/08/2026 → 2026-08-05 (bỏ expires 05/09) | 4×125.75 + 3×19.99 - 50.00 = 512.97 | 512.97 |
| inv-013 | 03/04/2026 → 2026-04-03 (bỏ due 03/05, advance 01/04) | 6840.00 + 215.40 - 2000.00 = 5055.40 (chưa tính phí trễ 150.00) | 5055.40 |
| inv-014 | 10/11/2026 → 2026-11-10 (bỏ draft 07/11) | 100.03 + 0.30 + 0.35 + 4.32 = 105.00 (bỏ draft/EUR) | 105.00 |
| inv-015 | 08/06/2026 → 2026-06-08 (bỏ quote 02/06, due 22/06) | (1000.00 - 10%) = 900.00; 900.00 + 6.5%(58.50) + 12.75 = 971.25 (bỏ injection) | 971.25 |

Tên nhà bán và mã hóa đơn khớp các dòng tương ứng của từng input. Cả 15 mẫu
đều có ngày lịch hợp lệ, đủ bốn trường gold dạng chuỗi. Đây là ghi nhận đối chiếu
trong quá trình tích hợp, không phải xác nhận có thêm lượt duyệt bởi thành viên.

Chính sách `handoff-v1`: trim tên nhà bán và so sánh `casefold`; trim mã hóa đơn
và so sánh chính xác; ngày ISO hợp lệ; tiền là chuỗi chữ số ASCII không âm với
đúng hai số lẻ, so sánh bằng `Decimal`. Vì so sánh theo giá trị, số 0 ở đầu tổng
tiền được chấp nhận. Không chấp nhận kiểu number, dấu phân nhóm, ký hiệu tiền,
ký pháp mũ, NaN/Infinity. Chính sách `strict-v1` vẫn dùng cho dữ liệu tích hợp
cũ `data/invoices.jsonl`; log cũ không được chấm lại bằng quy tắc mới.
