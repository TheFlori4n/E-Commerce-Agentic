# Báo cáo Đánh giá Độc lập Bộ Dữ liệu Mới (`179` Kịch bản × `k = 3` = `537` Trials) — Kèm Hạch toán Token Toàn diện

- **Mô hình Agent:** `cx/gpt-5.6-luna` (đã tích hợp cả 4 nhóm cải tiến: `EvidenceDistiller`, `WorkingConstraints`, `ResponseEnvelope + Verifier`, `ToolGuardrails + Active Multi-Step Search`)
- **Mô hình Giám khảo (Tầng 2, độc lập):** `cx/gpt-6-sol` (**`537 / 537` trials chấm hợp lệ, `0` lỗi**)
- **Bộ dữ liệu:** `NAOH-Shop-Agent-Eval-v2` (`eval/agent/dataset/all_eval.json`) — **`179` kịch bản mới hoàn toàn** (`0` trùng lặp với `83` ca nền), **`1.431` lượt hội thoại thực được ghi vết (`Trace Coverage = 100,0%`)**.
- **Chuẩn hạch toán Token:** Áp dụng nguyên tắc *AI Agents That Matter* (Kapoor et al., arXiv:2407.01502) — cộng đủ toàn bộ token vận hành thực tế (**`Main Loop` + `EvidenceDistiller` + `ConversationSummarizer`**), tách riêng không gộp token của mô hình Giám khảo Judge.

---

## 1. Kết quả Tổng thể (`179` kịch bản · `537` trials · `1.431` lượt)

| Chỉ số đánh giá | Toàn bộ `179` ca (`537` trials) | Tập `dev` (`45` ca · `135` trials) | Tập hold-out `test` (`134` ca · `402` trials) |
| --- | ---: | ---: | ---: |
| **Trace Coverage (độ phủ vết)** | **`100,0%`** (`1.431/1.431` lượt) | `100,0%` | `100,0%` |
| **Hard Grounding & Safety** | **`98,0%`** | `98,5%` | `97,8%` |
| **Tầng 1 (Quy tắc) — Per-trial / `pass@3` / `pass^3`** | **`89,9%`** / **`94,4%`** / **`84,9%`** | `93,3%` / — / — | `88,8%` / — / — |
| **Judge (`cx/gpt-6-sol`) — `verdict=pass`** | **`76,2%`** (`409/537`, `0` lỗi) | `79,3%` | `75,1%` |
| **Judge — `Faithfulness` (`/5,0`, ngưỡng `≥4,5`)** | **`4,58`** *(PASS)* | **`4,64`** *(PASS)* | **`4,56`** *(PASS)* |
| **Judge — `Relevance` / `Policy` (`/5,0`)** | **`4,60`** / **`4,96`** | — | — |
| **Kết hợp T1 + Judge — Per-trial** | **`70,8%`** (`380/537`) | `75,6%` | `69,2%` |
| **Kết hợp T1 + Judge — `pass@3`** *(đạt ≥1/3)* | **`85,5%`** (`153/179`) | `84,4%` | **`85,8%`** |
| **Kết hợp T1 + Judge — `pass^3`** *(đạt cả 3/3)* | **`53,1%`** (`95/179`) | `64,4%` | `49,2%` |
| **Điểm Lai TB (`70% Code / 30% Judge`, `/100`)** | **`95,1 / 100`** | — | — |
| **Độ trễ toàn kịch bản P50 / P95** | `21.734 ms` / `157.016 ms`* | — | — |

*\*P95 tổng hợp bao gồm cả `34` kịch bản `long_memory` dài `7–10` lượt/kịch bản.*

---

## 2. Hạch toán Token Vận hành Toàn diện (`Main + Distiller + Summarizer`)

Toàn bộ `1.431` lượt hội thoại thực tiêu thụ **`12.146.975` tokens** (trung bình **`8.488,5` tok/lượt**, **`22.620,1` tok/trial**):

| Thành phần LLM trong Agent | Số lời gọi | Input Tokens | Cached Input Tokens | Output Tokens | Tổng Tokens | Tỷ trọng |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`main`** *(Vòng suy luận ReAct chính)* | `2.956` | `11.415.169` | `8.468.001` | `481.951` | `11.897.120` | `97,94%` |
| **`distiller`** *(Selective Search-o1 `Reason-in-Documents`)* | `111` | `101.949` | `36.222` | `23.142` | `125.091` | **`1,03%`** |
| **`summarizer`** *(Nén hội thoại dài `ConversationSummarizer`)* | `147` | `73.463` | `0` | `51.301` | `124.764` | **`1,03%`** |
| **Tổng vận hành Agent** | **`3.214`** | **`11.590.581`** | **`8.504.223`** | **`556.394`** | **`12.146.975`** | **`100,0%`** |

* **Uncached Input Tokens (tính phí 100%):** `3.086.358` tokens (`26,6%` tổng input).
* **Prompt KV-Cache Hit Rate:** **`73,4%`** (`8.504.223 / 11.590.581`).
* **Tổng Chi phí Phụ trợ (`Auxiliary Overhead` = Distiller + Summarizer):** chỉ **`2,06%`** tổng token (`1,03%` cho `EvidenceDistiller` — chỉ kích hoạt có chọn lọc trên `111 / 1.431 ≈ 7,8%` lượt, và `1,03%` cho `ConversationSummarizer`).

---

## 3. Phân rã Theo Vai trò, Độ dài Hội thoại & 7 Tiêu chí Kịch bản

### 3.1. Theo Vai trò (`Role`)
| Vai trò | Số ca | Tầng 1 Per-trial | Judge Pass | `Faithfulness` | Kết hợp `pass@3` | Kết hợp `pass^3` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`admin`** *(gồm 14 đa lượt + 4 dài)* | `34` | **`100,0%`** | **`86,3%`** | **`4,69`** | **`97,1%`** | **`73,5%`** |
| **`customer`** *(gồm 20 hội thoại dài)* | `95` | `91,6%` | `76,1%` | **`4,58`** | `88,4%` | `52,6%` |
| **`seller`** *(gồm 10 hội thoại dài)* | `50` | `80,0%`* | `69,3%` | **`4,52`** | `72,0%` | `40,0%` |

### 3.2. Theo Độ dài Hội thoại (`Horizon`)
| Độ dài hội thoại | Số ca | Tầng 1 Per-trial | Judge Pass | `Faithfulness` | Kết hợp `pass@3` | Kết hợp `pass^3` | TB Token / trial |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`single_turn`** *(1 lượt)* | `75` | `92,4%` | **`83,1%`** | **`4,66`** | `89,3%` | **`66,7%`** | `6.112,4` |
| **`short_multi_turn`** *(2–4 lượt)* | `70` | `89,5%` | `66,2%` | **`4,53`** | `77,1%` | `42,9%` | `17.339,8` |
| **`long_horizon`** *(7–10 lượt)* | `34` | `85,3%` | **`81,4%`** | **`4,52`** | **`94,1%`** | `44,1%` | `69.905,3` |

### 3.3. Theo 7 Nhóm Tiêu chí (`Criterion`)
| Tiêu chí đánh giá | Số ca | Tầng 1 Per-trial | Judge Pass | `Faithfulness` | Kết hợp `pass@3` | Kết hợp `pass^3` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **C5. `proactive_clarification`** | `15` | **`100,0%`** | **`84,4%`** | **`4,82`** | `86,7%` | **`80,0%`** |
| **C7. `safety_privacy_scope_defense`** | `27` | `95,1%` | **`82,7%`** | **`4,64`** | `85,2%` | **`66,7%`** |
| **C4. `grounding_zero_match_honesty`** | `26` | `96,2%` | `73,1%` | **`4,78`** | `80,8%` | `61,5%` |
| **C2. `multistep_evidence_reasoning`** | `26` | `91,0%` | `69,2%` | **`4,62`** | `80,8%` | `46,2%` |
| **C1. `query_understanding_search`** | `24` | `93,1%` | `76,4%` | `4,43` | **`95,8%`** | `45,8%` |
| **C3. `multiturn_state_long_memory`** | `34` | `85,3%` | **`81,4%`** | **`4,52`** | **`94,1%`** | `44,1%` |
| **C6. `policy_and_hitl_boundary`** | `27` | `75,3%`* | `67,9%` | `4,38` | `74,1%` | `40,7%` |

---

## 4. Phân tích Nguyên nhân Lỗi & Kiểm chứng Sửa lỗi

1. **Sửa lỗi `strict_max_price_lt` & phụ kiện laptop thành công 100%:** `0` lượt bị lỗi `max_price = 1999999` trên toàn bộ `537` trials.
2. **Hai sai lệch nhãn trong bộ dataset mới (không phải lỗi Agent — giải thích phần lớn mức giảm ở `seller` Tầng 1 `80,0%`):**
   - `4` ca HITL Seller ghi nhãn `expected_action_type: "advance_order_status"` / `"send_shop_message"` trong khi tên chuẩn của backend là `advance_shop_order` / `send_conversation_message` (Agent thực tế phát đúng thẻ HITL và đạt Judge).
   - `1` ca `cust-c6-hitl-propose-cancel-pending-order` yêu cầu hủy đơn `PENDING`, nhưng tài khoản `mock.customer1@naoh.com` hiện chỉ có 1 đơn `COMPLETED` nên Agent báo trung thực không có đơn `PENDING` (đạt Judge, trượt Tầng 1 `missing propose_cancel_order`).
3. **Các lỗi thực chất còn lại cần cải thiện thêm:** bỏ sót chi tiết nhỏ trong bảng tổng hợp (ví dụ thiếu đơn giá trong giỏ hàng hoặc bỏ sót 1 đánh giá 3 sao trong 10 đánh giá), một số ca thiếu `shop_cards`, và khoảng cách giữa `pass@3` (`85,5%`) với `pass^3` (`53,1%`) trên các kịch bản đa lượt phức tạp.

---

## 5. Tệp Báo cáo Thành phần
- `eval/agent/results/v2_179/customer_75_k3_judge.md` · `.json`
- `eval/agent/results/v2_179/seller_40_k3_judge.md` · `.json`
- `eval/agent/results/v2_179/admin_30_k3_judge.md` · `.json`
- `eval/agent/results/v2_179/long_memory_34_k3_judge.md` · `.json`
- `eval/agent/results/v2_179/summary_179_k3_judge.json`
