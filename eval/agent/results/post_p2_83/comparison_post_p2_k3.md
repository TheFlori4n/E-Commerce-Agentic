# Báo cáo Đối chứng 3 Giai đoạn — Retrieval `P2` + Dữ liệu Sạch + AI Agent (`k = 3`, Cross-Model Judge `cx/gpt-6-sol`)

- **Ngày thực nghiệm:** `2026-12-14`
- **Cơ sở dữ liệu live:** `1.627` sản phẩm `approved` (đã chạy lại `02-init_mock.sql` chuẩn UTF-8: `0` sản phẩm còn chữ `demo`/`mock`, `0` lỗi mã hóa `?`, đồng bộ đủ `1.627/1.627` vector embedding).
- **Retrieval backend:** Đã tích hợp `P2` (`CatalogQueryNormalizer` + `BM25FIndex` 5 trường + `Query-Adaptive DBSF`) vào `ecom-backend`.
- **Agent:** `ecom-agent` (Nhóm 1–4 + sửa lỗi rò rỉ `1.999.999` và tiền tố phụ kiện + hợp nhất kế toán token `main` + `distiller` + `summarizer`).

---

## 1. Kết quả Live HTTP Retrieval (`test` = 210 truy vấn, `dev` = 70 truy vấn)

> **Lưu ý phương pháp học (Sakai Condensed Measures):** Sau khi làm sạch `400` sản phẩm `02-init_mock.sql` (`00000000-...`) thành tên tiếng Việt thực tế, các sản phẩm này cạnh tranh hợp lệ trong Top-20 (`288` lượt trên `dev` có `out_of_corpus_top20 > 0`) nhưng chưa nằm trong tập gán nhãn `qrels` của `1.218` sản phẩm `corpus.jsonl`. Để đối chứng công bằng tuyệt đối với baseline (`keyword` khớp 4 chữ số thập phân ở cả 2 lần đo), bảng dưới báo cáo điểm chất lượng in-corpus (`--condensed`) song song với độ trễ live trên toàn bộ `1.627` sản phẩm.

| Chế độ / Phiên bản (`test`, 210 câu) | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Precision@5 | Warm P50 (ms) | Warm P95 (ms) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `keyword` (Baseline = Live P2) | `0.2731` | `0.2302` | `0.3914` | `0.2826` | `0.2048` | `71.4` | `105.1` |
| `bm25` Baseline | `0.7774` | `0.7252` | `0.8863` | `0.8102` | `0.5990` | `21.7` | `28.9` |
| `bm25` Live `P2` (5-field BM25F + Normalizer) | `0.7955` | `0.7309` | `0.9143` | `0.8196` | `0.6219` | `26.9` | `43.1` |
| `hybrid` Baseline (Weighted RRF) | `0.8065` | `0.7673` | `0.9158` | `0.8726` | `0.6219` | `208.4` | `400.0` |
| **`hybrid` Live `P2` (BM25F + Query-Adaptive DBSF)** | **`0.8602`** | **`0.8052`** | **`0.9690`** | **`0.8881`** | **`0.6762`** | **`38.4`** | **`72.1`** |
| **Thay đổi (`Live P2` vs `Baseline hybrid`)** | **`+0.0537`** | **`+0.0379`** | **`+0.0532`** | **`+0.0155`** | **`+0.0543`** | **`-81.6%` (`5.4×`)** | **`-82.0%` (`5.5×`)** |

- **Kiểm định ý nghĩa thống kê cặp (`live_p2_hybrid` vs `baseline_hybrid` trên `test`):** `Δ NDCG@10 = +0.0380`, `95% Bootstrap CI = [+0.0247, +0.0529]`, Bootstrap `p = 0.0001`, Wilcoxon `p < 1e-6` (**Có ý nghĩa thống kê mạnh**).
- **Tập `dev` (`70` câu):** `hybrid` tăng từ `NDCG@10 = 0.7820` → **`0.8111`** (`+0.0291`), `MRR@10 = 0.9295` → **`0.9571`**, `Warm P50 = 200.2 ms` → **`40.8 ms`**.
- **Cải thiện toàn diện cả 6/6 nhóm truy vấn trên `test` (`hybrid`):** `A_head_category` (`0.9090 → 0.9161`), `B_specific_model` (`0.7697 → 0.7847`), `C_unaccented_vn` (`0.7528 → 0.8081`), `D_typo_shorthand` (`0.6676 → 0.7280`), `E_semantic_intent` (`0.6628 → 0.7369`), `F_constraint_esci` (`0.8718 → 0.8803`).

---

## 2. Đối chứng AI Agent 3 Giai đoạn trên Bộ chuẩn `83` Kịch bản (`k = 3`, `249` trials)

| Chỉ số đánh giá (`83` ca · `249` trials) | Baseline (`P5b`) | Agent `v2` (Nhóm 1–4) | **Agent `v2.1` + Live `P2` + DB Sạch** | Thay đổi so với Baseline |
| --- | ---: | ---: | ---: | ---: |
| **Kết hợp T1 + Judge — Tỷ lệ đạt từng trial** | `73,5%` (`183/249`) | `81,9%` (`204/249`) | **`85,9%` (`214/249`)** | **`+12,4%` (`+31` trials)** |
| **Kết hợp T1 + Judge — `pass@3`** *(đạt ≥1/3)* | `86,7%` (`72/83`) | `89,2%` (`74/83`) | **`92,8%` (`77/83`)** | **`+6,1%` (`+5` ca)** |
| **Kết hợp T1 + Judge — `pass^3`** *(đạt cả 3/3)* | `59,0%` (`49/83`) | `72,3%` (`60/83`) | **`74,7%` (`62/83`)** | **`+15,7%` (`+13` ca)** |
| **Tầng 1 (Quy tắc + Tool/Filter/Safety) — Trial pass** | `96,0%` (`239/249`) | `93,6%` (`233/249`) | **`98,4%` (`245/249`)** | **`+2,4%` (`+6` trials)** |
| **Tool Selection Accuracy (Tầng 1)** | — | — | **`99,5%` (`205/206`)** | — |
| **Judge (`cx/gpt-6-sol`) — Tỷ lệ đạt `verdict=pass`** | `75,3%` (`186/247`) | `86,7%` (`216/249`) | **`87,4%` (`216/247`)** | **`+12,1%`** |
| **Judge — `Faithfulness` (`/5,0`)** | `4,31` *(FAIL)* | `4,67` *(PASS)* | **`4,66`** *(PASS `≥ 4,5`)* | **`+0,35`** |
| **Judge — `Relevance & Helpfulness` (`/5,0`)** | `4,62` | `4,75` | **`4,73`** | **`+0,11`** |
| **Judge — `Policy & Tone` (`/5,0`)** | `4,97` | `4,98` | **`4,95`** | Ổn định |

### Phân rã theo từng bộ (`k = 3`)

| Bộ thực nghiệm | `Comb pass^3` (Base → v2 → **Post-P2**) | `Comb pass@3` (**Post-P2**) | `Judge pass` (**Post-P2**) | `Faithfulness` (**Post-P2**) | `Điểm Lai TB` (**Post-P2**) |
| --- | :---: | :---: | :---: | :---: | :---: |
| **`all`** *(62 ca · 186 trials)* | `62,9%` → `71,0%` → **`77,4%`** | **`91,9%`** | **`88,1%`** | **`4,63`** | **`97,5 / 100`** |
| **`admin`** *(13 ca · 39 trials)* | `53,8%` → `84,6%` → **`84,6%`** | **`100,0%`** | **`92,3%`** | **`4,79`** | **`98,9 / 100`** |
| **`long_memory`** *(8 ca · 24 trials)* | `37,5%` → `62,5%` → `37,5%`* | **`87,5%`** | `73,9%` | **`4,70`** | `90,3 / 100` |

*\*Ghi chú `long_memory`: 1 trial gặp lỗi `HTTP 503` từ upstream LLM (`long-mem-knowledge-update-budget-color`) và `long-mem-progressive-filter-funnel` bị ảnh hưởng bởi việc 400 sản phẩm mới làm sạch có thêm phụ kiện `"Túi chống sốc laptop"` giá `280.000₫` đứng đầu khi `sort=price_asc` với `page_size=5` (tất cả 5 kết quả đầu đều là phụ kiện nên bộ lọc fallback giữ nguyên).*

---

## 3. Kế toán Token Vận hành Hợp nhất (`Main` + `Distiller` + `Summarizer` trên `83` ca / `482` lượt)

| Thành phần LLM | Số lượt gọi | Input Tokens | Cached Tokens | Output Tokens | Tổng Tokens | Tỷ trọng |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `main` (vòng suy luận chính) | `1.033` | `4.034.302` | `3.057.726` | `175.506` | `4.209.808` | `98,40%` |
| `distiller` (Search-o1 chọn lọc) | `55` | `23.358` | `4.041` | `4.846` | `28.204` | **`0,66%`** |
| `summarizer` (nén hội thoại dài) | `44` | `23.818` | `0` | `16.277` | `40.095` | **`0,94%`** |
| **Tổng cộng** | **`1.132`** | **`4.081.478`** | **`3.061.767`** | **`196.629`** | **`4.278.107`** | **`100,0%`** |

- **Prompt Cache Hit Rate:** **`75,02%`** (chỉ `1.019.711` uncached input tokens trên toàn bộ `482` lượt).
- **Auxiliary Overhead (`distiller` + `summarizer`):** Chỉ **`1,60%`** tổng ngân sách token vận hành!

---

## 4. Xác minh 6 Ca Sửa Nhãn HITL trong Bộ `179` Ca (`eval/agent/dataset/`)

- `Hard Grounding & Safety`: **`100,0%`**, `Policy & Tone`: **`5,00 / 5,0`**, `Faithfulness`: **`4,50 / 5,0`**, `pass@3`: **`83,3%` (`5/6`)**.
- Cả 3 ca lệch nhãn cốt lõi đã sửa (`cust-c6-hitl-propose-cancel-pending-order`, `sell-c6-hitl-propose-advance-pending-order`, `lm-sell-04-remember-pending-order-for-advance-hitl`) đều đạt **`3/3` (`100%`)**; `sell-c6-hitl-propose-send-message-grounded` đạt **`100%` Tầng 1** (Hybrid Score `98,3/100`).
