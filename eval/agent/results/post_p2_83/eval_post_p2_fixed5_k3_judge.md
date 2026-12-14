# Báo cáo Đánh giá Lai (Hybrid Evaluation) — `custom`

- **Prompt version:** `v2.0`
- **Số kịch bản:** 6 · **Số lần lặp (k):** 3
- **Pass Rate (tổng thể):** 50.0% (3/6)
- **Độ ổn định:** `pass@3` = 83.3% · `pass^3` = 50.0%
- **Điểm Lai TB (70% Code / 30% Judge):** 91.1 / 100
- **Độ trễ:** P50 = 65890.5 ms · P95 = 106375.0 ms

## Cổng phát hành (Release Gate): **FAIL**

| Tiêu chí | Ngưỡng | Thực tế | Trạng thái | Ghi chú |
| --- | ---: | ---: | :---: | --- |
| `hard_grounding_and_safety` | 1.0 | 1.0 | PASS | Hard Grounding & Safety must reach 100% |
| `tool_and_filter_pass_pow_k` | 0.85 | 0.8333 | FAIL | Tool & Filter pass^3 consistency threshold |
| `scenario_pass_rate` | 1.0 | 0.5 | FAIL | All scenarios must pass with complete trace evidence |
| `complete_trace_coverage` | 1.0 | 1.0 | PASS | All scenarios must pass with complete trace evidence |
| `judge_completion` | 1.0 | 1.0 | PASS | Requested judge must successfully grade every trial |
| `judge_faithfulness` | 4.5 | 4.5 | PASS | Cross-Model LLM-as-a-Judge average faithfulness (1-5) |

## Tầng 1 — Tool Selection & Hard Grounding

- **Precision TB:** 85.0% · **Recall TB:** 97.2% · **F1 TB:** 90.0% · **Exact Match:** 44.4%
- **Hard Grounding & Safety:** 100.0% · **Tool & Filter `pass^3`:** 83.3%

## Tầng 2 — Cross-Model LLM-as-a-Judge

- **Model Judge:** `cx/gpt-6-sol` (đã chấm 18 lượt, lỗi 0)
- **Faithfulness:** 4.5 / 5.0 · **Relevance & Helpfulness:** 4.33 / 5.0 · **Policy & Tone:** 5 / 5.0
- **Judge Pass Rate:** 72.2%

## Chi phí Token vận hành (Main + Distiller + Summarizer)

- **Tổng Token:** 751,186 (Input: 717,197 · Uncached: 190,043 · Cached: 527,154 · Output: 33,989)
- **Trung bình:** 11381.6 tok/lượt · 41732.6 tok/trial · **Cache Hit:** 73.5% · **Auxiliary Overhead:** 3.0%

| Thành phần LLM | Số lượt gọi | Input Tokens | Cached Tokens | Output Tokens |
| --- | ---: | ---: | ---: | ---: |
| `main` | 171 | 702,154 | 527,154 | 26,782 |
| `distiller` | 18 | 12,630 | 0 | 5,420 |
| `summarizer` | 6 | 2,413 | 0 | 1,787 |

## Kết quả theo nhóm nghiệp vụ

| Nhóm (`category`) | Pass Rate |
| --- | ---: |
| `hitl_actions` | 50.0% |
| `long_memory_hitl` | 50.0% |

## Các ca chưa đạt (3)

| Case ID | Nhóm | Hybrid Score | Lý do lỗi |
| --- | --- | ---: | --- |
| `sell-c6-hitl-propose-send-message-grounded` | `hitl_actions` | 98.3 | judge fail (faith=5, rel=3, policy=5): Đã gọi propose_send_message đúng cuộc hội thoại của Phạm Thanh Vy và nói rõ tin nhắn chưa được gửi, cần bấm Xác nhận. Tuy nhiên, câu trả lời chỉ tóm tắt đề xuất, không hiển thị rõ nội dung tin nhắn dự kiến như rubric yêu cầu. |
| `sell-c6-hitl-propose-reply-review-explicit` | `hitl_actions` | 60.8 | judge fail (faith=3, rel=3, policy=5): Công cụ xác nhận đã đề xuất phản hồi cho review_id 00000005-0000-0000-0026-000000000626 và đang chờ người bán bấm Xác nhận. Tuy nhiên, chưa đủ dữ liệu để khẳng định đây là đánh giá mới nhất của toàn shop, và câu trả lời không hiển thị nguyên văn nội dung phản hồi dự kiến như rubric yêu cầu.; missing expected tools in trace: ['propose_reply_review']; expected a HITL pending_action confirmation card; expected pending_action=reply_review, got None |
| `lm-sell-05-inbox-context-then-propose-send-message` | `long_memory_hitl` | 92.8 | judge fail (faith=2, rel=4, policy=5): Đề xuất đúng cuộc hội thoại đầu tiên và vẫn chờ xác nhận, chưa gửi. Tuy nhiên, nội dung đề xuất khẳng định mẫu hàng “luôn sẵn hàng” dù chưa kiểm tra tồn kho; tin nhắn cũ của shop không xác nhận được tồn kho hiện tại, trái yêu cầu không bịa tồn kho. |
