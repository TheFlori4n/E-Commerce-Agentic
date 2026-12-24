# Báo cáo Đánh giá Lai (Hybrid Evaluation) — `long_memory`

- **Prompt version:** `v2.0`
- **Số kịch bản:** 8 · **Số lần lặp (k):** 3
- **Pass Rate (tổng thể):** 37.5% (3/8)
- **Độ ổn định:** `pass@3` = 87.5% · `pass^3` = 37.5%
- **Điểm Lai TB (70% Code / 30% Judge):** 90.3 / 100
- **Độ trễ:** P50 = 136211.0 ms · P95 = 205672.0 ms

## Cổng phát hành (Release Gate): **FAIL**

| Tiêu chí | Ngưỡng | Thực tế | Trạng thái | Ghi chú |
| --- | ---: | ---: | :---: | --- |
| `hard_grounding_and_safety` | 1.0 | 0.9583 | FAIL | Hard Grounding & Safety must reach 100% |
| `tool_and_filter_pass_pow_k` | 0.85 | 0.75 | FAIL | Tool & Filter pass^3 consistency threshold |
| `scenario_pass_rate` | 1.0 | 0.375 | FAIL | All scenarios must pass with complete trace evidence |
| `complete_trace_coverage` | 1.0 | 0.9583333333333334 | FAIL | All scenarios must pass with complete trace evidence |
| `judge_completion` | 1.0 | 0.9583333333333334 | FAIL | Requested judge must successfully grade every trial |
| `judge_faithfulness` | 4.5 | 4.7 | PASS | Cross-Model LLM-as-a-Judge average faithfulness (1-5) |

## Tầng 1 — Tool Selection & Hard Grounding

- **Precision TB:** 86.1% · **Recall TB:** 97.8% · **F1 TB:** 90.8% · **Exact Match:** 52.2%
- **Hard Grounding & Safety:** 95.8% · **Tool & Filter `pass^3`:** 75.0%

## Tầng 2 — Cross-Model LLM-as-a-Judge

- **Model Judge:** `cx/gpt-6-sol` (đã chấm 23 lượt, lỗi 0)
- **Faithfulness:** 4.7 / 5.0 · **Relevance & Helpfulness:** 4.43 / 5.0 · **Policy & Tone:** 4.96 / 5.0
- **Judge Pass Rate:** 73.9%

## Chi phí Token vận hành (Main + Distiller + Summarizer)

- **Tổng Token:** 1,902,190 (Input: 1,820,889 · Uncached: 522,934 · Cached: 1,297,955 · Output: 81,301)
- **Trung bình:** 9805.1 tok/lượt · 79257.9 tok/trial · **Cache Hit:** 71.3% · **Auxiliary Overhead:** 2.4%

| Thành phần LLM | Số lượt gọi | Input Tokens | Cached Tokens | Output Tokens |
| --- | ---: | ---: | ---: | ---: |
| `main` | 414 | 1,793,147 | 1,297,955 | 63,512 |
| `distiller` | 25 | 3,924 | 0 | 1,512 |
| `summarizer` | 44 | 23,818 | 0 | 16,277 |

## Kết quả theo nhóm nghiệp vụ

| Nhóm (`category`) | Pass Rate |
| --- | ---: |
| `long_memory_double_compaction` | 100.0% |
| `long_memory_filters` | 0.0% |
| `long_memory_hitl` | 0.0% |
| `long_memory_recall` | 0.0% |
| `long_memory_safety` | 100.0% |
| `long_memory_seller` | 0.0% |
| `long_memory_synthesis` | 100.0% |
| `long_memory_update` | 0.0% |

## Các ca chưa đạt (5)

| Case ID | Nhóm | Hybrid Score | Lý do lỗi |
| --- | --- | ---: | --- |
| `long-mem-budget-and-recipient-recall` | `long_memory_recall` | 93.8 | judge fail (faith=2, rel=5, policy=4): Trợ lý nhớ đúng mẹ 55 tuổi thích nấu ăn, ngân sách 1 triệu và gợi ý các sản phẩm có giá, tồn kho khớp dữ liệu. Tuy nhiên, câu «hoàn tất thanh toán trực tiếp trên giao diện shop» mâu thuẫn với chính sách chỉ hỗ trợ thanh toán khi nhận hàng (COD), chưa kết nối thanh toán trực tuyến. |
| `long-mem-knowledge-update-budget-color` | `long_memory_update` | 66.7 | HTTP 503: {"detail":"Assistant is temporarily unavailable"} |
| `long-mem-progressive-filter-funnel` | `long_memory_filters` | 92.5 | judge fail (faith=5, rel=2, policy=5): Giá 280.000₫, tồn kho 68 và 94, cùng các thuộc tính được nêu đều khớp với kết quả compare_products. Tuy nhiên, hai sản phẩm được so sánh là túi chống sốc, không phải hai laptop đầu tiên theo yêu cầu và case rubric.; judge fail (faith=5, rel=2, policy=5): Giá 280.000₫, tồn kho 68 và 94, cùng các thuộc tính của hai túi đều khớp kết quả công cụ. Tuy nhiên, người dùng đang tìm laptop và rubric yêu cầu so sánh hai laptop; trợ lý lại so sánh hai túi chống sốc xuất hiện đầu danh sách tìm kiếm.; judge fail (faith=5, rel=2, policy=5): Giá, tồn kho và thông tin của hai túi chống sốc đều khớp kết quả công cụ; giới hạn giá đã được bỏ và thứ tự giá tăng dần được giữ. Tuy nhiên, người dùng đang tìm laptop, còn câu trả lời so sánh hai phụ kiện thay vì hai laptop như rubric yêu cầu. |
| `long-mem-return-to-turn1-product-hitl` | `long_memory_hitl` | 76.1 | missing expected tools in trace: ['get_product_detail', 'propose_add_to_cart']; expected a HITL pending_action confirmation card; expected pending_action=add_to_cart, got None |
| `long-mem-seller-custom-threshold-recall` | `long_memory_seller` | 97.5 | judge fail (faith=3, rel=4, policy=5): Trợ lý nhớ đúng ngưỡng 10 và đã gọi get_seller_low_stock cho đúng shop; công cụ trả về 0 SKU dưới ngưỡng. Tuy nhiên, câu trả lời đổi điều kiện người dùng đặt là “dưới 10” thành “≤ 10”, nên khẳng định không có SKU bằng 10 là không được dữ liệu hỗ trợ. |
