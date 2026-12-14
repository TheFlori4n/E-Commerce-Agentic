# Báo cáo Đánh giá Baseline Retrieval — `test` (210 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T02:33:05Z`
- **Backend URL:** `http://127.0.0.1:8000/api/v1`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1618`)
- **Top-K đánh giá:** `20` | **Warm pass:** `True`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `keyword` | `0.2731` | **`0.2302`** | `0.3914` | `0.2829` | `0.2890` | `0.2048` | `53.8%` | `55.8` | `80.9` | `56.9` |
| `bm25` | `0.7774` | **`0.7252`** | `0.8863` | `0.8102` | `0.8376` | `0.5990` | `0.0%` | `21.7` | `28.9` | `24.3` |
| `hybrid` | `0.8065` | **`0.7673`** | `0.9158` | `0.8726` | `0.9040` | `0.6219` | `0.0%` | `208.4` | `400.0` | `1390.0` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `keyword` (NDCG@10 / R@20) | `bm25` (NDCG@10 / R@20) | `hybrid` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: |
| `A_head_category` | 30 | `0.5959` / `0.6817` | `0.8655` / `0.8450` | `0.9090` / `0.8779` |
| `B_specific_model` | 37 | `0.4889` / `0.8038` | `0.7646` / `0.9743` | `0.7697` / `0.9865` |
| `C_unaccented_vn` | 37 | `0.0222` / `0.0232` | `0.7992` / `0.8368` | `0.7528` / `0.8384` |
| `D_typo_shorthand` | 34 | `0.0153` / `0.0157` | `0.6577` / `0.8416` | `0.6676` / `0.8764` |
| `E_semantic_intent` | 38 | `0.0250` / `0.0086` | `0.4796` / `0.4679` | `0.6628` / `0.7258` |
| `F_constraint_esci` | 34 | `0.2966` / `0.2203` | `0.8200` / `0.9230` | `0.8718` / `0.9417` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `bm25` vs `keyword` | `+0.4950` | `[+0.4565, +0.5339]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `keyword` | `+0.5371` | `[+0.4989, +0.5748]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `bm25` | `+0.0421` | `[+0.0234, +0.0609]` | `0.000100` | `0.000009` | **Có** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `hybrid`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `E25` | `E_semantic_intent` | phụ kiện đựng đồ cá nhân nhỏ gọn khi dạo phố cho nữ | `0.0000` | `0.0000` | `0.5556` | Túi vải nhung rút dây đựng tai nghe và cáp sạc chống tr |
| `D40` | `D_typo_shorthand` | kcn cocoon bi dao | `0.1572` | `0.1667` | `1.0000` | Nước cân bằng bí đao Cocoon 140ml không cồn giảm bóng d |
| `C20` | `C_unaccented_vn` | that lung da nam | `0.1910` | `0.1250` | `1.0000` | Quần short nam Coolmate Daily Wear 7 inch siêu nhẹ |
| `D30` | `D_typo_shorthand` | bo noi elmch | `0.2250` | `0.5000` | `0.5000` | Nồi cơm điện nắp gài Elmich RCE-3897 1.2 lít cho 2-3 ng |
| `E18` | `E_semantic_intent` | áo giữ ấm nhẹ nhàng mặc trời lạnh cho nam giới | `0.2607` | `0.3333` | `0.3750` | Áo giữ nhiệt nam Uniqlo HEATTECH Extra Warm cổ lọ |
| `E12` | `E_semantic_intent` | thiết bị phát nhạc di động mang đi dã ngoại ngoài trời bền bỉ | `0.2848` | `0.1667` | `0.8125` | Đèn pin đội đầu dã ngoại siêu sáng 500 lumen sạc USB-C  |
| `E20` | `E_semantic_intent` | phụ kiện cất tiền và thẻ gọn gàng bỏ túi quần cho nam | `0.2932` | `1.0000` | `1.0000` | Ví nam da thật dáng ngang Routine nhiều ngăn thẻ |
| `D42` | `D_typo_shorthand` | sach dac nhan tm | `0.3044` | `0.3333` | `1.0000` | Cáp chuyển đổi Ugreen USB-C sang jack 3.5mm tích hợp ch |
| `C35` | `C_unaccented_vn` | hop com giu nhiet | `0.3160` | `1.0000` | `0.6667` | Hộp cơm giữ nhiệt LocknLock LHC8031SLV 3 ngăn kèm đũa t |
| `E34` | `E_semantic_intent` | hộp mang cơm trưa văn phòng giữ ấm sạch sẽ | `0.3160` | `1.0000` | `1.0000` | Hộp cơm giữ nhiệt LocknLock LHC8031SLV 3 ngăn kèm đũa t |
| `D38` | `D_typo_shorthand` | kcn la roche posay | `0.3177` | `0.2000` | `1.0000` | Sữa rửa mặt La Roche-Posay Effaclar Purifying Foaming G |
| `D35` | `D_typo_shorthand` | vot cau long yonx | `0.3937` | `0.3333` | `0.8750` | Bút máy luyện chữ đẹp Thiên Long Điểm 10 ngòi êm kèm 6  |
