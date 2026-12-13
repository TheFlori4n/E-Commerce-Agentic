# NAOH Real-Time Marketplace Simulation (LLM-Powered)

Mô phỏng hoạt động sàn thương mại điện tử theo thời gian thực (**không dùng file catalog tĩnh, không gọi `ecom-agent`**): sử dụng **LLM (chuẩn OpenAI-compatible `/chat/completions`)** để sinh dữ liệu tiếng Việt chuẩn sàn TMĐT, sau đó validate và gọi trực tiếp REST API của `ecom-backend` (`/api/v1/*`).

## Các dữ liệu được LLM sinh động

- **Sản phẩm mới (`publish_product`)**: Tên, mô tả chi tiết (220–600 ký tự), giá VND đúng phân khúc danh mục, 2 biến thể JSON → Seller đăng bán & gửi duyệt (trạng thái `pending` chờ Admin duyệt thủ công).
- **Khách hàng mới (`register_customer`)**: Họ tên, SĐT và địa chỉ giao hàng thật tại Việt Nam → đăng ký + thêm địa chỉ mặc định.
- **Đánh giá sản phẩm (`post_review`)**: Nhận xét tự nhiên bám sát đúng tên sản phẩm và mức sao (3–5★) cho các đơn đã `DELIVERED`.
- **Hội thoại khách – shop (`shop_message`)**: Câu hỏi của khách và câu trả lời của chủ shop theo đúng gian hàng/sản phẩm.
- **Hồ sơ mở shop (`seller_application`)**: Tên gian hàng tự nhiên, slug hợp lệ, loại hình kinh doanh → nộp hồ sơ ở trạng thái `pending` chờ Admin duyệt thủ công.
- **Không có thao tác Admin và không gọi `ecom-agent`**: Bộ mô phỏng chỉ đóng vai **Khách hàng** và **Chủ gian hàng (Seller)**.
- **Các luồng còn lại** (`browse_and_engage`, `place_and_progress_order`, `restock_low_inventory`) gọi thẳng API `ecom-backend` dựa trên dữ liệu thực trên sàn và nhóm sở thích (cohort) của từng khách hàng.

## Cấu hình biến môi trường

Xem mẫu tại [.env.simulation.example](.env.simulation.example). Simulator tự động đọc `SIM_LLM_*` (hoặc fallback sang `OPENAI_*`):

```powershell
$env:SIM_LLM_API_BASE="https://openrouter.ai/api/v1"
$env:SIM_LLM_API_KEY="<YOUR_API_KEY>"
$env:SIM_LLM_MODEL="openai/gpt-4o-mini"
$env:PYTHONPATH="D:\1_IUH\KLTN\KLTN_Code\data_simulation"
```

## Cách chạy

```powershell
# 1. Kiểm thử dry-run (không gọi LLM và không ghi dữ liệu backend)
uv run --directory ecom-backend python -m sim --mode burst --events 15 --dry-run

# 2. Chạy real-time simulation (cứ 2-8 giây phát sinh 1 sự kiện, dừng sau 10 phút)
uv run --directory ecom-backend python -m sim --mode realtime --interval-min 2 --interval-max 8 --duration 600

# 3. Chạy đợt nạp nhanh (burst) 30 sự kiện
uv run --directory ecom-backend python -m sim --mode burst --events 30 --seed 42
```

## Chạy bằng Docker Compose

Dịch vụ `data-simulation` được cấu hình sẵn trong [docker-compose.yml](../docker-compose.yml) với profile `simulation` (chỉ bật khi bạn gọi `--profile simulation`, không tự chạy khi mở hệ thống bình thường):

```powershell
# 1. Tạo file env cho simulation từ mẫu và điền SIM_LLM_API_KEY
Copy-Item data_simulation\.env.simulation.example data_simulation\.env.simulation

# 2. Chạy thử dry-run trong container (không gọi LLM, không ghi dữ liệu)
docker compose --profile simulation run --rm data-simulation --mode burst --events 10 --dry-run

# 3. Chạy real-time simulation chạy nền cùng backend
docker compose --profile simulation up -d --build data-simulation
docker compose logs -f data-simulation

# 4. Dừng simulation (không ảnh hưởng các service khác)
docker compose --profile simulation stop data-simulation
```

## Kiểm thử đơn vị

```powershell
$env:PYTHONPATH="D:\1_IUH\KLTN\KLTN_Code\data_simulation"
uv run --directory ecom-backend pytest ..\data_simulation\tests\test_simulation.py -v
```
