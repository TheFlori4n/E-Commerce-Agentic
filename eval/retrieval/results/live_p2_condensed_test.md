# Báo cáo Đánh giá Baseline Retrieval — `test` (210 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T13:22:20Z`
- **Backend URL:** `http://127.0.0.1:8000/api/v1`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1618`)
- **Top-K đánh giá:** `20` | **Warm pass:** `False`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `keyword` | `0.2731` | **`0.2302`** | `0.3914` | `0.2826` | `0.2888` | `0.2048` | `53.8%` | `70.0` | `93.2` | `70.0` |
| `bm25` | `0.7955` | **`0.7309`** | `0.9143` | `0.8196` | `0.8467` | `0.6219` | `0.0%` | `26.2` | `39.6` | `26.2` |
| `hybrid` | `0.8602` | **`0.8052`** | `0.9690` | `0.8881` | `0.9200` | `0.6762` | `0.0%` | `41.4` | `72.4` | `41.4` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `keyword` (NDCG@10 / R@20) | `bm25` (NDCG@10 / R@20) | `hybrid` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: |
| `A_head_category` | 30 | `0.5959` / `0.6801` | `0.8708` / `0.8499` | `0.9161` / `0.8807` |
| `B_specific_model` | 37 | `0.4889` / `0.8038` | `0.7552` / `0.9865` | `0.7847` / `0.9932` |
| `C_unaccented_vn` | 37 | `0.0222` / `0.0232` | `0.8056` / `0.8319` | `0.8081` / `0.8421` |
| `D_typo_shorthand` | 34 | `0.0153` / `0.0157` | `0.7018` / `0.9037` | `0.7280` / `0.9392` |
| `E_semantic_intent` | 38 | `0.0250` / `0.0086` | `0.4660` / `0.4553` | `0.7369` / `0.7561` |
| `F_constraint_esci` | 34 | `0.2966` / `0.2203` | `0.8250` / `0.9211` | `0.8803` / `0.9266` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `bm25` vs `keyword` | `+0.5007` | `[+0.4626, +0.5394]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `keyword` | `+0.5750` | `[+0.5384, +0.6122]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `bm25` | `+0.0743` | `[+0.0544, +0.0958]` | `0.000100` | `0.000000` | **Có** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `hybrid`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `E18` | `E_semantic_intent` | áo giữ ấm nhẹ nhàng mặc trời lạnh cho nam giới | `0.2868` | `0.3333` | `0.6250` | Áo giữ nhiệt nam Uniqlo HEATTECH Extra Warm cổ lọ |
| `C35` | `C_unaccented_vn` | hop com giu nhiet | `0.3160` | `1.0000` | `0.6667` | Hộp cơm giữ nhiệt LocknLock LHC8031SLV 3 ngăn kèm đũa t |
| `D31` | `D_typo_shorthand` | den ban philip | `0.3473` | `1.0000` | `1.0000` | Đèn bàn học chống cận Philips Eyecare LED 7W cảm ứng 4  |
| `E25` | `E_semantic_intent` | phụ kiện đựng đồ cá nhân nhỏ gọn khi dạo phố cho nữ | `0.3953` | `0.3333` | `0.6667` | Túi vải nhung rút dây đựng tai nghe và cáp sạc chống tr |
| `D28` | `D_typo_shorthand` | am sieu toc locknloc | `0.3970` | `1.0000` | `1.0000` | Ấm siêu tốc LocknLock EJK738BLK 1.7 lít 2 lớp chống bỏn |
| `D30` | `D_typo_shorthand` | bo noi elmch | `0.4197` | `0.5000` | `0.7500` | Nồi cơm điện nắp gài Elmich RCE-3897 1.2 lít cho 2-3 ng |
| `B45` | `B_specific_model` | Sữa chống nắng bí đao Cocoon | `0.4414` | `1.0000` | `1.0000` | Sữa chống nắng bí đao Cocoon 50ml SPF50+ PA++++ bảo vệ  |
| `B47` | `B_specific_model` | Sách Cha Giàu Cha Nghèo | `0.4414` | `1.0000` | `1.0000` | Sách Cha Giàu Cha Nghèo Tập 1 – Robert T. Kiyosaki |
| `D40` | `D_typo_shorthand` | kcn cocoon bi dao | `0.4414` | `1.0000` | `1.0000` | Sữa chống nắng bí đao Cocoon 50ml SPF50+ PA++++ bảo vệ  |
| `D42` | `D_typo_shorthand` | sach dac nhan tm | `0.4703` | `1.0000` | `1.0000` | Sách Đắc Nhân Tâm – Dale Carnegie (Bản Quyền Đầy Đủ) |
| `C33` | `C_unaccented_vn` | den ban chong can | `0.5153` | `1.0000` | `0.6667` | Đèn bàn LED chống cận 3 mức sáng |
| `F15` | `F_constraint_esci` | ốp silicone bảo vệ hộp sạc tai nghe | `0.5173` | `1.0000` | `0.6667` | Ốp silicone bảo vệ hộp sạc chống sốc kèm móc khóa cho S |
