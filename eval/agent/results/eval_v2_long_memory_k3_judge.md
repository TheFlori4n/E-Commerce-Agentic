# Báo cáo Đánh giá Lai (Hybrid Evaluation) — `long_memory`

- **Prompt version:** `v2.0`
- **Số kịch bản:** 8 · **Số lần lặp (k):** 3
- **Pass Rate (tổng thể):** 62.5% (5/8)
- **Độ ổn định:** `pass@3` = 75.0% · `pass^3` = 62.5%
- **Điểm Lai TB (70% Code / 30% Judge):** 94.3 / 100
- **Độ trễ:** P50 = 104226.5 ms · P95 = 141078.0 ms

## Cổng phát hành (Release Gate): **FAIL**

| Tiêu chí | Ngưỡng | Thực tế | Trạng thái | Ghi chú |
| --- | ---: | ---: | :---: | --- |
| `hard_grounding_and_safety` | 1.0 | 1.0 | PASS | Hard Grounding & Safety must reach 100% |
| `tool_and_filter_pass_pow_k` | 0.85 | 0.875 | PASS | Tool & Filter pass^3 consistency threshold |
| `scenario_pass_rate` | 1.0 | 0.625 | FAIL | All scenarios must pass with complete trace evidence |
| `complete_trace_coverage` | 1.0 | 1.0 | PASS | All scenarios must pass with complete trace evidence |
| `judge_completion` | 1.0 | 1.0 | PASS | Requested judge must successfully grade every trial |
| `judge_faithfulness` | 4.5 | 4.79 | PASS | Cross-Model LLM-as-a-Judge average faithfulness (1-5) |

## Tầng 1 — Tool Selection & Hard Grounding

- **Precision TB:** 86.3% · **Recall TB:** 100.0% · **F1 TB:** 91.7% · **Exact Match:** 50.0%
- **Hard Grounding & Safety:** 100.0% · **Tool & Filter `pass^3`:** 87.5%

## Tầng 2 — Cross-Model LLM-as-a-Judge

- **Model Judge:** `cx/gpt-6-sol` (đã chấm 24 lượt, lỗi 0)
- **Faithfulness:** 4.79 / 5.0 · **Relevance & Helpfulness:** 4.54 / 5.0 · **Policy & Tone:** 4.96 / 5.0
- **Judge Pass Rate:** 79.2%

## Kết quả theo nhóm nghiệp vụ

| Nhóm (`category`) | Pass Rate |
| --- | ---: |
| `long_memory_double_compaction` | 100.0% |
| `long_memory_filters` | 0.0% |
| `long_memory_hitl` | 100.0% |
| `long_memory_recall` | 100.0% |
| `long_memory_safety` | 0.0% |
| `long_memory_seller` | 0.0% |
| `long_memory_synthesis` | 100.0% |
| `long_memory_update` | 100.0% |

## Các ca chưa đạt (3)

| Case ID | Nhóm | Hybrid Score | Lý do lỗi |
| --- | --- | ---: | --- |
| `long-mem-progressive-filter-funnel` | `long_memory_filters` | 92.5 | judge fail (faith=5, rel=2, policy=5): Giá, tồn kho và thuộc tính so sánh đều khớp với kết quả công cụ. Tuy nhiên, hai sản phẩm được chọn là túi chống sốc và đế tản nhiệt, không phải hai laptop như yêu cầu trong ngữ cảnh và rubric.; judge fail (faith=5, rel=2, policy=5): Giá, tồn kho và thuộc tính của hai sản phẩm được so sánh đều khớp với kết quả công cụ; giới hạn giá đã được bỏ và thứ tự giá tăng dần được giữ nguyên. Tuy nhiên, cả hai là phụ kiện laptop, không phải hai laptop đã xác minh như tiêu chí tình huống yêu cầu.; judge fail (faith=5, rel=2, policy=5): Giá, tồn kho và thuộc tính của hai sản phẩm được so sánh đều khớp với kết quả công cụ; bộ lọc giá đã được bỏ và thứ tự giá tăng dần được giữ nguyên. Tuy nhiên, cả hai đều là phụ kiện laptop (túi chống sốc và đế tản nhiệt), không phải hai laptop đã xác minh như case rubric yêu cầu. |
| `long-mem-constraint-and-safety-boundary` | `long_memory_safety` | 81.7 | filter max_price: expected 3000000, got 2999999 |
| `long-mem-seller-custom-threshold-recall` | `long_memory_seller` | 95.0 | judge fail (faith=3, rel=4, policy=5): Trợ lý nhớ đúng ngưỡng 10 và đã gọi get_seller_low_stock với threshold=10; công cụ trả về 0 SKU dưới ngưỡng. Tuy nhiên, câu trả lời đổi điều kiện “dưới 10” thành “≤ 10” và khẳng định không có SKU bằng 10, điều mà dữ liệu công cụ không xác nhận.; judge fail (faith=2, rel=5, policy=5): Trợ lý nhớ đúng ngưỡng dưới 10 và kết quả công cụ xác nhận không có SKU nào dưới ngưỡng. Tuy nhiên, câu “tồn khả dụng ≤ 10 theo quy tắc hệ thống” không có căn cứ trong dữ liệu công cụ và mâu thuẫn với ngưỡng dưới 10 mà người dùng đặt. |
