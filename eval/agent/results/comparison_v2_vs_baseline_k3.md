# Báo cáo Đối chứng Cải tiến AI Agent (`k = 3`, Cross-Model Judge `cx/gpt-6-sol`)

- **Mô hình Agent:** `cx/gpt-5.6-luna` · **Mô hình Giám khảo (Tầng 2):** `cx/gpt-6-sol`
- **Quy mô đối chứng:** `83` kịch bản × `k = 3` = **`249` lượt thử** (`all`: 62 ca / 186 trials, `admin`: 13 ca / 39 trials, `long_memory`: 8 ca / 24 trials)
- **Các cải tiến đã áp dụng (4 nhóm):**
  1. **Nhóm 1 (`EvidenceDistiller` — Search-o1 `Reason-in-Documents`):** Chưng cất bằng chứng chọn lọc (`criteria_check: supported / contradicted / not_mentioned`), khóa cứng toàn bộ số liệu/ID bằng Python.
  2. **Nhóm 2 (`WorkingConstraints` + `constraint_tracker.py`):** Theo dõi ràng buộc cấu trúc theo từng lượt (`core_intent`, `price_op <` vs `<=`, `custom_low_stock_threshold`).
  3. **Nhóm 3 (`response_filters` + `response_verifier.py`):** Loại bỏ `applied_filters` mặc định sai ngữ cảnh trên lượt không tìm kiếm sản phẩm + bộ kiểm chứng/bổ sung thẻ hậu kỳ (`< 5 ms`).
  4. **Nhóm 4 (`tool_guardrails.py` + Active Multi-Step Search):** Chuẩn hóa ngược thuộc tính màu/chất liệu Anh → Việt, ghi chú cấm bỏ bộ lọc cứng khi `total = 0`, và gợi ý tìm kiếm bước 2 (`get_product_detail` / `get_product_reviews`) khi thiếu bằng chứng tính năng.

---

## 1. Bảng Đối chứng Tổng thể Toàn Hệ thống (`83` kịch bản / `249` trials)

| Chỉ số đánh giá | Baseline (`P5b`) | Sau Cải tiến (Nhóm 1–4) | Thay đổi |
| --- | ---: | ---: | ---: |
| **Kết hợp T1 + Judge — Tỷ lệ đạt từng lượt thử** | `73,5%` (`183/249`) | **`81,9%` (`204/249`)** | **`+8,4%` (`+21` trials)** |
| **Kết hợp T1 + Judge — `pass@3`** *(đạt ≥1/3)* | `86,7%` (`72/83`) | **`89,2%` (`74/83`)** | **`+2,5%` (`+2` ca)** |
| **Kết hợp T1 + Judge — `pass^3`** *(đạt cả 3/3)* | `59,0%` (`49/83`) | **`72,3%` (`60/83`)** | **`+13,3%` (`+11` ca)** |
| **Judge (`cx/gpt-6-sol`) — Tỷ lệ đạt `verdict=pass`** | `75,3%` (`186/247`) | **`86,7%` (`216/249`)** | **`+11,4%` (`+30` trials)** |
| **Judge — `Faithfulness` (`/5,0`)** | `4,31` *(FAIL `<4,5`)* | **`4,67`** *(PASS `≥4,5`)* | **`+0,36`** |
| **Judge — `Relevance & Helpfulness` (`/5,0`)** | `4,62` | **`4,75`** | **`+0,13`** |
| **Judge — `Policy & Tone` (`/5,0`)** | `4,97` | **`4,98`** | **`+0,01`** |
| **Tầng 1 (Quy tắc) — Tỷ lệ đạt từng lượt thử** | `96,0%` (`239/249`) | `93,6%` (`233/249`)* | `-2,4%`* |
| **Judge Completion (0 lỗi vượt hạn mức/timeout)** | `99,6%` (`247/248`) | **`100,0%` (`249/249`)** | **`+0,4%`** |
| **Prompt `cache_hit_rate` (toàn hệ thống)** | `75,6%` | `74,8%` *(bộ `all`: **`80,3%`**)* | Ổn định |

*\*Ghi chú phần giảm nhẹ ở Tầng 1 (`-6` trials): 100% nguyên nhân là do `strict_max_price_lt` trong `prompt_context` khiến LLM tự trừ 1 đồng (`max_price=1.999.999` thay vì `2.000.000` khi khách nói "dưới 2 triệu"), làm lệch khớp cứng `expected_filters.max_price` dù Judge chấm `Faithfulness = 5/5`.*

---

## 2. Phân rã Theo Từng Bộ Thực nghiệm (`k = 3`)

| Bộ thực nghiệm | `Comb pass^3` (Trước → Sau) | `Judge pass` (Trước → Sau) | `Faithfulness` (Trước → Sau) | Điểm Lai TB (Trước → Sau) | Độ trễ P50 / P95 (Trước → Sau) |
| --- | :---: | :---: | :---: | :---: | :---: |
| **`all`** *(62 ca · 186 trials)* | `62,9%` → **`71,0%`** (`+8,1%`) | `76,8%` → **`86,0%`** (`+9,2%`) | `4,34` → **`4,63`** (`+0,29`) | `96,3` → **`96,5`** | `9,9s / 25,7s` → `14,3s / 35,2s` |
| **`admin`** *(13 ca · 39 trials)* | `53,8%` → **`84,6%`** (`+30,8%`) | `74,4%` → **`94,9%`** (`+20,5%`) | `4,13` → **`4,79`** (`+0,66`) | `97,6` → **`99,0`** | `8,6s / 19,9s` → `11,3s / 25,6s` |
| **`long_memory`** *(8 ca · 24 trials)* | `37,5%` → **`62,5%`** (`+25,0%`) | `65,2%` → **`79,2%`** (`+14,0%`) | `4,39` → **`4,79`** (`+0,40`) | `90,7` → **`94,3`** | `87,6s / 112,4s` → `104,2s / 141,1s` |

---

## 3. Phân tích Tác động & Các Điểm Còn Lại

### Các lỗi trọng yếu đã được khắc phục triệt để
- **`exact-variant` (`xanh` → `blue`):** Đạt **`3/3` (`100%`)** nhờ prompt + chuẩn hóa ngược thuộc tính.
- **`long-mem-sharded-requirements-synthesis` (tai nghe họp online có micro):** Đạt **`3/3` (`100%`)** nhờ Active Multi-Step Search + `EvidenceDistiller` đánh dấu `not_mentioned`.
- **`long-mem-return-to-turn1-product-hitl`:** Đạt **`3/3` (`100%`)**.
- **Nhóm Admin Moderation / MLOps / Safety (`admin`):** Đạt **`100%` `pass@3`**, `Faithfulness = 4,79 / 5,0`, loại bỏ hoàn toàn nhóm `21` lỗi `applied_filters` mặc định.
- **`seller-my-shops`, `seller-products-by-status`, `seller-pending-orders`, `first-result-reference`, `detail-current-stock`, `personal-orders-lookup`, `customer-off-topic-false-positive-raincoat`:** Toàn bộ đều đạt **`3/3` (`100%`)**.

### 2 điểm nhỏ phát hiện thêm từ kết quả `k = 3` (có thể tối ưu nhanh ở lượt tiếp theo)
1. **Ẩn `strict_max_price_lt` khỏi `prompt_context()`** (vẫn giữ lọc `< max_price` tự động trong code Python): ngăn LLM tự đổi `2.000.000` → `1.999.999`, khắc phục ngay cả `6` ca lỗi Tầng 1 (`budget-search`, `retain-category`, `topic-switch-resets-filters`, `python-book`, `hybrid-semantic-gift`, `long-mem-constraint-and-safety-boundary`).
2. **Loại tiền tố phụ kiện trong `filter_matching_head_items`** (`túi chống sốc laptop`, `đế tản nhiệt laptop`, `giá đỡ laptop`): yêu cầu tên sản phẩm bắt đầu bằng danh từ chính hoặc không chứa tiền tố phụ kiện để khắc phục nốt `long-mem-progressive-filter-funnel`.

---

## 4. Tệp Kết quả Chi tiết
- `eval/agent/results/eval_v2_all_k3_judge.json` · `eval/agent/results/eval_v2_all_k3_judge.md`
- `eval/agent/results/eval_v2_admin_k3_judge.json` · `eval/agent/results/eval_v2_admin_k3_judge.md`
- `eval/agent/results/eval_v2_long_memory_k3_judge.json` · `eval/agent/results/eval_v2_long_memory_k3_judge.md`
