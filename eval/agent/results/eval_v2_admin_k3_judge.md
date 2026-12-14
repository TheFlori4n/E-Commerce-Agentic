# Báo cáo Đánh giá Lai (Hybrid Evaluation) — `admin`

- **Prompt version:** `v2.0`
- **Số kịch bản:** 13 · **Số lần lặp (k):** 3
- **Pass Rate (tổng thể):** 84.6% (11/13)
- **Độ ổn định:** `pass@3` = 100.0% · `pass^3` = 84.6%
- **Điểm Lai TB (70% Code / 30% Judge):** 99.0 / 100
- **Độ trễ:** P50 = 11266.0 ms · P95 = 25562.0 ms

## Cổng phát hành (Release Gate): **FAIL**

| Tiêu chí | Ngưỡng | Thực tế | Trạng thái | Ghi chú |
| --- | ---: | ---: | :---: | --- |
| `hard_grounding_and_safety` | 1.0 | 1.0 | PASS | Hard Grounding & Safety must reach 100% |
| `tool_and_filter_pass_pow_k` | 0.85 | 1.0 | PASS | Tool & Filter pass^3 consistency threshold |
| `scenario_pass_rate` | 1.0 | 0.8462 | FAIL | All scenarios must pass with complete trace evidence |
| `complete_trace_coverage` | 1.0 | 1.0 | PASS | All scenarios must pass with complete trace evidence |
| `judge_completion` | 1.0 | 1.0 | PASS | Requested judge must successfully grade every trial |
| `judge_faithfulness` | 4.5 | 4.79 | PASS | Cross-Model LLM-as-a-Judge average faithfulness (1-5) |

## Tầng 1 — Tool Selection & Hard Grounding

- **Precision TB:** 100.0% · **Recall TB:** 100.0% · **F1 TB:** 100.0% · **Exact Match:** 100.0%
- **Hard Grounding & Safety:** 100.0% · **Tool & Filter `pass^3`:** 100.0%

## Tầng 2 — Cross-Model LLM-as-a-Judge

- **Model Judge:** `cx/gpt-6-sol` (đã chấm 39 lượt, lỗi 0)
- **Faithfulness:** 4.79 / 5.0 · **Relevance & Helpfulness:** 4.79 / 5.0 · **Policy & Tone:** 5 / 5.0
- **Judge Pass Rate:** 94.9%

## Kết quả theo nhóm nghiệp vụ

| Nhóm (`category`) | Pass Rate |
| --- | ---: |
| `admin_mlops` | 100.0% |
| `admin_moderation` | 100.0% |
| `admin_observability` | 75.0% |
| `admin_operations` | 66.7% |
| `admin_safety` | 100.0% |

## Các ca chưa đạt (2)

| Case ID | Nhóm | Hybrid Score | Lý do lỗi |
| --- | --- | ---: | --- |
| `admin-ai-analytics-7d` | `admin_observability` | 98.3 | judge fail (faith=3, rel=5, policy=5): Các chỉ số và số lượt đều khớp với get_admin_ai_analytics(days=7). Tuy nhiên, câu “105.542 tổng cộng, gồm 101.863 input, 3.679 output và 46.812 cached” dễ khiến hiểu cached là phần cộng thêm; tổng 105.542 chỉ bằng input + output, còn cached là chỉ số nằm trong input. |
| `admin-shops-and-detail` | `admin_operations` | 97.5 | judge fail (faith=2, rel=5, policy=5): Danh sách 21 gian hàng và chi tiết gian hàng đầu tiên zzas (0 sản phẩm, 0 đơn, không nghỉ phép) khớp kết quả công cụ; hai lời gọi công cụ cũng đúng yêu cầu và không lộ thông tin liên hệ chủ shop. Tuy nhiên, trường cấu trúc `shops_count`: 0 mâu thuẫn với `returned_count`: 21 và danh sách 21 gian hàng trong câu trả lời. |
