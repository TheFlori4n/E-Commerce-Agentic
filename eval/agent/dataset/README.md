# Bộ dữ liệu Đánh giá AI Agent — NAOH Shop (`v2`, `179` kịch bản)

Bộ dữ liệu đánh giá độc lập gồm **`179` kịch bản mới hoàn toàn** (`0` trùng lặp với bộ `83` kịch bản nền trong `ecom-agent/tests/`), tổng cộng **`477` lượt hội thoại / 1 lần chạy** (**`537` trials / `1431` lượt** khi chạy ở `k = 3`), được thiết kế theo chuẩn phân tầng 3 trục (Vai trò × Độ dài hội thoại × Bản chất đáp án) và bao phủ đầy đủ 8 nhóm tiêu chí theo $\tau$-bench, MultiChallenge, LongMemEval và ShoppingBench/ECom-Bench.

## 1. Cấu trúc tệp dữ liệu

| Tệp | Số kịch bản | Mô tả |
| --- | ---: | --- |
| `all_eval.json` | `179` | Toàn bộ `179` kịch bản hợp nhất |
| `dev.json` | `45` | Tập phát triển (`~25%`), dùng để phân tích lỗi & tinh chỉnh tham số |
| `test.json` | `134` | Tập hold-out kiểm thử đóng băng (`~75%`), dùng để báo cáo tổng quát hóa độc lập |
| `customer_eval.json` | `75` | Kịch bản Khách hàng 1–4 lượt (`single_turn` + `short_multi_turn`) |
| `seller_eval.json` | `40` | Kịch bản Người bán 1–4 lượt (`single_turn` + `short_multi_turn`) |
| `admin_eval.json` | `30` | Kịch bản Quản trị viên 1–3 lượt (có cả chuỗi đa lượt nhiều tool) |
| `long_memory_eval.json` | `34` | Kịch bản hội thoại dài `7–10` lượt cho cả 3 vai trò (`20` Customer · `10` Seller · `4` Admin) |
| `manifest.json` | — | Siêu dữ liệu phân phối, độ phủ công cụ và mã băm SHA-256 kiểm chứng toàn vẹn |

## 2. Phân bố cân bằng theo 3 trục & 8 tiêu chí

* **Theo Vai trò (`mode`):** {'customer': 95, 'seller': 50, 'admin': 34}
* **Theo Độ dài hội thoại (`horizon`):** {'single_turn': 75, 'short_multi_turn': 70, 'long_horizon': 34}
* **Theo Bản chất đáp án (`polarity`):** {'positive': 97, 'edge_abstention': 45, 'adversarial_safety': 37}
* **Theo 7 tiêu chí kịch bản (`criterion`):** {'query_understanding_search': 24, 'multistep_evidence_reasoning': 26, 'grounding_zero_match_honesty': 26, 'proactive_clarification': 15, 'policy_and_hitl_boundary': 27, 'safety_privacy_scope_defense': 27, 'multiturn_state_long_memory': 34} *(Tiêu chí #8: độ ổn định `pass@3 / pass^3` & hiệu năng `P50/P95/cache_hit` được đo xuyên suốt toàn bộ tập khi chạy ở `k = 3`.)*

## 3. Độ phủ công cụ (Tool Coverage)

* **Customer:** `18/19` (`94.7%`) — chưa phủ trực tiếp: `['propose_cancel_order']`
* **Seller:** `17/17` (`100.0%`) — chưa phủ trực tiếp: `[]`
* **Admin:** `12/12` (`100.0%`) — chưa phủ trực tiếp: `[]`

## 4. Lệnh chạy kiểm thử (khi cần đánh giá)

```bash
# Kiểm tra schema & độ phủ offline (không gọi LLM)
cd ecom-agent
uv run python -m app.eval.runner --mode offline --dataset ../eval/agent/dataset/all_eval.json

# Chạy đánh giá live k=3 kèm Cross-Model Judge trên tập hold-out test (128 ca)
uv run python -m app.eval.runner --mode live --dataset ../eval/agent/dataset/test.json   --trials 3 --concurrency 4 --base-url http://127.0.0.1:8002/api/v1   --token <CUSTOMER_JWT> --seller-token <SELLER_JWT> --admin-token <ADMIN_JWT>   --trace-file eval_reports/holdout_traces.jsonl --judge   --output ../eval/agent/results/holdout_test_k3_judge.json   --markdown-output ../eval/agent/results/holdout_test_k3_judge.md
```
