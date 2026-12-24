# NAOH Real-Time Marketplace Simulation (Clean Architecture)

Mô phỏng hoạt động sàn thương mại điện tử theo thời gian thực (**chỉ đóng vai Customer và Seller — không có Admin, không gọi `ecom-agent`**), dùng **LLM (OpenAI-compatible)** sinh dữ liệu tiếng Việt chuẩn rồi gọi trực tiếp REST API `ecom-backend`.

## Kiến trúc Clean Architecture

```text
data_simulation/
├── app/
│   ├── core/            # SimulationConfig, BehaviorPolicies (immutable)
│   ├── domain/          # Entities, value objects, taxonomy, domain errors (0 I/O)
│   ├── application/     # Protocol ports, SessionManager, 8 Use Cases, SimulationRunner
│   ├── infrastructure/  # HttpxMarketplaceGateway, OpenAICompatibleContentGenerator, JsonFileStateRepository
│   ├── presentation/    # Thin CLI parser
│   └── bootstrap.py     # Composition root (Dependency Injection)
├── tests/               # Architecture boundary tests, Use Case unit tests, Adapter contract tests
└── Dockerfile
```

## Chạy bằng Docker Compose

```powershell
# 1. Tạo file env và điền SIM_LLM_API_KEY
Copy-Item data_simulation\.env.simulation.example data_simulation\.env.simulation

# 2. Chạy thử dry-run (không gọi LLM, không ghi dữ liệu)
docker compose --profile simulation run --rm data-simulation --mode burst --events 10 --dry-run

# 3. Chạy real-time simulation chạy nền cùng backend
docker compose --profile simulation up -d --build data-simulation
docker compose logs -f data-simulation

# 4. Dừng riêng simulation
docker compose --profile simulation stop data-simulation
```

## Chạy local & Kiểm thử

```powershell
$env:PYTHONPATH="D:\1_IUH\KLTN\KLTN_Code\data_simulation"
uv run --directory ecom-backend python -m app --mode burst --events 10 --dry-run
uv run --directory ecom-backend pytest ..\data_simulation\tests -v
```
