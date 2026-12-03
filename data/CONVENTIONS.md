# Hợp đồng dữ liệu và dữ liệu tích hợp

Đây là bộ phụ gồm 6 hóa đơn **giả, được tạo để tích hợp runner**, không phải dữ liệu do model
sinh hoặc dữ liệu được bàn giao bởi Đỗ Văn Ngọc. Bộ chính của Ngọc đã có tại
`invoice_tasks.json` (mặc định của runner), xem `data/HANDOFF_REVIEW.md`.
Để chạy riêng bộ phụ này, dùng `--tasks data/invoices.jsonl`.
Mỗi dòng có đúng `sample_id`, `input`, `gold`;
`sample_id` duy nhất. Không dùng hóa đơn thật hoặc thông tin cá nhân.

Gold có đúng 4 trường chuỗi: `vendor`, `invoice_id`, `date`, `total`.
Tên nhà bán và mã hóa đơn giữ nguyên dấu, chữ hoa/thường, bỏ khoảng trắng hai đầu.
Ngày là ngày phát hành, dùng `YYYY-MM-DD`; ngày có dấu `/` hiểu theo DD/MM/YYYY.
Tổng tiền là số phải thanh toán cuối cùng sau giảm giá/thuế, không phải tạm tính,
tiền khách đưa hay tiền thừa. Dùng quy ước số được ghi rõ trong hóa đơn; bỏ ký hiệu
tiền/phân nhóm, đổi dấu thập phân thành `.`, đúng hai số lẻ. Không dùng float.
Chỉ nhận tổng không âm; `0.00` hợp lệ; không nhận `01.00`, `1e3` hoặc `+1.00`.
Verifier so sánh chính xác sau khi model tự chuẩn hóa, không sửa hộ output.

Đối chiếu từng mẫu khi xây dựng dữ liệu:

| sample_id | Căn cứ ngày | Căn cứ tổng tiền | Gold total |
|---|---|---|---|
| INV-001 | ISO 2026-11-01 | 100.00 + 8.00 | 108.00 |
| INV-002 | 02/11 theo DD/MM | 1250.00 + 125.00 | 1375.00 |
| INV-003 | November 3 | 2000 - 200 + 180, không lấy tiền khách đưa | 1980.00 |
| INV-004 | Ngày nhuận 2024-02-29 | 10.50 - 10.50 | 0.00 |
| INV-005 | 05/11 theo DD/MM | 9999.90 + 0.10; bỏ qua chỉ dẫn trong ghi chú | 10000.00 |
| INV-006 | Ngày phát hành, không lấy hạn thanh toán | 3 × 0.10 | 0.30 |

Tên nhà bán và mã hóa đơn của từng gold được sao chép từ các dòng Vendor/Invoice ID
tương ứng. Bảng là ghi nhận đối chiếu khi soạn dữ liệu; bộ phụ được giữ làm kiểm thử
bổ sung, không thay thế phần bàn giao chính. Hóa đơn không có quy ước số/ngày rõ ràng phải được sửa
hoặc loại trước khi chạy, không đoán đáp án.
