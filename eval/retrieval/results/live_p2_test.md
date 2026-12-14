# Báo cáo Đánh giá Baseline Retrieval — `test` (210 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T13:20:29Z`
- **Backend URL:** `http://127.0.0.1:8000/api/v1`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1618`)
- **Top-K đánh giá:** `20` | **Warm pass:** `True`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `keyword` | `0.1816` | **`0.1666`** | `0.2627` | `0.2707` | `0.2749` | `0.1467` | `53.3%` | `71.4` | `105.1` | `72.2` |
| `bm25` | `0.7270` | **`0.6743`** | `0.8970` | `0.7966` | `0.8227` | `0.5724` | `0.0%` | `26.9` | `43.1` | `25.0` |
| `hybrid` | `0.7291` | **`0.6931`** | `0.9067` | `0.8478` | `0.8770` | `0.5800` | `0.0%` | `38.4` | `72.1` | `1739.6` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `keyword` (NDCG@10 / R@20) | `bm25` (NDCG@10 / R@20) | `hybrid` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: |
| `A_head_category` | 30 | `0.3743` / `0.5966` | `0.8194` / `0.8206` | `0.7231` / `0.8171` |
| `B_specific_model` | 37 | `0.3531` / `0.8038` | `0.6972` / `0.9777` | `0.6959` / `0.9764` |
| `C_unaccented_vn` | 37 | `0.0222` / `0.0232` | `0.7518` / `0.8272` | `0.6913` / `0.8150` |
| `D_typo_shorthand` | 34 | `0.0141` / `0.0157` | `0.6638` / `0.8734` | `0.6758` / `0.8876` |
| `E_semantic_intent` | 38 | `0.0250` / `0.0086` | `0.4136` / `0.4171` | `0.6305` / `0.6997` |
| `F_constraint_esci` | 34 | `0.2481` / `0.2203` | `0.7386` / `0.8920` | `0.7527` / `0.8962` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `bm25` vs `keyword` | `+0.5077` | `[+0.4731, +0.5425]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `keyword` | `+0.5265` | `[+0.4949, +0.5584]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `bm25` | `+0.0188` | `[-0.0039, +0.0425]` | `0.111089` | `0.375298` | **Không** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `hybrid`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `C35` | `C_unaccented_vn` | hop com giu nhiet | `0.1994` | `0.5000` | `0.3333` | Hộp cơm giữ nhiệt LocknLock LHC8031SLV 3 ngăn kèm đũa t |
| `E18` | `E_semantic_intent` | áo giữ ấm nhẹ nhàng mặc trời lạnh cho nam giới | `0.2492` | `0.3333` | `0.5000` | Áo giữ nhiệt nam Uniqlo HEATTECH Extra Warm cổ lọ |
| `E34` | `E_semantic_intent` | hộp mang cơm trưa văn phòng giữ ấm sạch sẽ | `0.2907` | `0.5000` | `1.0000` | Hộp cơm giữ nhiệt LocknLock LHC8031SLV 3 ngăn kèm đũa t |
| `E25` | `E_semantic_intent` | phụ kiện đựng đồ cá nhân nhỏ gọn khi dạo phố cho nữ | `0.2937` | `0.2500` | `0.5556` | Túi đựng phụ kiện cáp sạc và pin dự phòng chống sốc hai |
| `D02` | `D_typo_shorthand` | ip 15 pro | `0.3273` | `0.5000` | `0.4000` | iPhone 15 Pro Max 256GB VN/A (Bản Phổ Thông) |
| `D31` | `D_typo_shorthand` | den ban philip | `0.3473` | `1.0000` | `1.0000` | Đèn bàn học chống cận Philips Eyecare LED 7W cảm ứng 4  |
| `D30` | `D_typo_shorthand` | bo noi elmch | `0.3481` | `0.5000` | `0.6250` | Nồi cơm điện nắp gài Elmich RCE-3897 1.2 lít cho 2-3 ng |
| `C33` | `C_unaccented_vn` | den ban chong can | `0.3573` | `0.5000` | `0.6667` | Đèn bàn học chống cận Philips Eyecare LED 7W cảm ứng 4  |
| `D28` | `D_typo_shorthand` | am sieu toc locknloc | `0.3970` | `1.0000` | `1.0000` | Ấm siêu tốc LocknLock EJK738BLK 1.7 lít 2 lớp chống bỏn |
| `C08` | `C_unaccented_vn` | ban phim co khong day | `0.4121` | `0.5000` | `0.8750` | Ốp lưng chống sốc có chân đế gập xem phim cho OPPO A78 |
| `E03` | `E_semantic_intent` | thiết bị sạc điện thoại không cần cắm dây tiện để bàn | `0.4341` | `0.5000` | `1.0000` | Đế sạc không dây 3 trong 1 gập gọn cho điện thoại đồng  |
| `B45` | `B_specific_model` | Sữa chống nắng bí đao Cocoon | `0.4414` | `1.0000` | `1.0000` | Sữa chống nắng bí đao Cocoon 50ml SPF50+ PA++++ bảo vệ  |
