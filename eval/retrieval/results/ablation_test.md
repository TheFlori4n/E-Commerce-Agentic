# Báo cáo Đánh giá Baseline Retrieval — `test` (210 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T03:12:33Z`
- **Backend URL:** `in-process (cached openrouter/qwen/qwen3-embedding-8b)`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1218`)
- **Top-K đánh giá:** `20` | **Warm pass:** `True`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `B1_keyword` | `0.3004` | **`0.2485`** | `0.4290` | `0.2812` | `0.2899` | `0.2200` | `53.8%` | `0.8` | `1.1` | `0.8` |
| `B2_bm25f` | `0.7692` | **`0.7195`** | `0.8801` | `0.8037` | `0.8311` | `0.5924` | `0.0%` | `0.7` | `2.3` | `0.8` |
| `B3_dense_vector` | `0.7524` | **`0.7122`** | `0.8480` | `0.7882` | `0.8190` | `0.5790` | `0.0%` | `0.1` | `0.2` | `0.1` |
| `B4_hybrid_rrf_1_1` | `0.7908` | **`0.7462`** | `0.9062` | `0.8630` | `0.8937` | `0.6048` | `0.0%` | `1.3` | `3.2` | `1.4` |
| `B5_hybrid_adaptive_rrf` | `0.8001` | **`0.7599`** | `0.9096` | `0.8744` | `0.9058` | `0.6171` | `0.0%` | `1.3` | `3.2` | `1.3` |
| `P1_norm_attr_bm25f_rrf` | `0.8193` | **`0.7751`** | `0.9298` | `0.8847` | `0.9166` | `0.6419` | `0.0%` | `1.2` | `2.6` | `1.3` |
| `P2_dbsf_convex` | `0.8617` | **`0.8030`** | `0.9738` | `0.8873` | `0.9192` | `0.6752` | `0.0%` | `1.3` | `2.4` | `1.4` |
| `P3_lightweight_ltr` | `0.8618` | **`0.8085`** | `0.9692` | `0.8842` | `0.9167` | `0.6705` | `0.0%` | `2.0` | `3.2` | `2.0` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `B1_keyword` (NDCG@10 / R@20) | `B2_bm25f` (NDCG@10 / R@20) | `B3_dense_vector` (NDCG@10 / R@20) | `B4_hybrid_rrf_1_1` (NDCG@10 / R@20) | `B5_hybrid_adaptive_rrf` (NDCG@10 / R@20) | `P1_norm_attr_bm25f_rrf` (NDCG@10 / R@20) | `P2_dbsf_convex` (NDCG@10 / R@20) | `P3_lightweight_ltr` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `A_head_category` | 30 | `0.6957` / `0.6702` | `0.8639` / `0.8450` | `0.8877` / `0.8464` | `0.9004` / `0.8824` | `0.9085` / `0.8784` | `0.9102` / `0.8780` | `0.9142` / `0.8851` | `0.9137` / `0.8783` |
| `B_specific_model` | 37 | `0.5064` / `0.8038` | `0.7625` / `0.9676` | `0.7691` / `0.9932` | `0.7725` / `0.9865` | `0.7724` / `0.9865` | `0.7745` / `0.9865` | `0.7835` / `0.9865` | `0.8049` / `0.9777` |
| `C_unaccented_vn` | 37 | `0.0222` / `0.0232` | `0.7819` / `0.8273` | `0.4394` / `0.4395` | `0.6681` / `0.8120` | `0.7187` / `0.8363` | `0.7270` / `0.8473` | `0.7977` / `0.8410` | `0.8219` / `0.8456` |
| `D_typo_shorthand` | 34 | `0.0203` / `0.0157` | `0.6500` / `0.8342` | `0.5671` / `0.7966` | `0.6662` / `0.8675` | `0.6770` / `0.8777` | `0.7179` / `0.9264` | `0.7245` / `0.9285` | `0.7763` / `0.9377` |
| `E_semantic_intent` | 38 | `0.0250` / `0.0086` | `0.4836` / `0.4548` | `0.7725` / `0.7564` | `0.6357` / `0.6924` | `0.6476` / `0.7268` | `0.6728` / `0.7447` | `0.7399` / `0.7671` | `0.6946` / `0.7584` |
| `F_constraint_esci` | 34 | `0.2975` / `0.2203` | `0.8105` / `0.9230` | `0.8702` / `0.9206` | `0.8701` / `0.9532` | `0.8683` / `0.9518` | `0.8804` / `0.9354` | `0.8810` / `0.9248` | `0.8643` / `0.9170` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `B2_bm25f` vs `B1_keyword` | `+0.4710` | `[+0.4311, +0.5114]` | `0.000100` | `0.000000` | **Có** |
| `B3_dense_vector` vs `B1_keyword` | `+0.4637` | `[+0.4200, +0.5074]` | `0.000100` | `0.000000` | **Có** |
| `B4_hybrid_rrf_1_1` vs `B1_keyword` | `+0.4977` | `[+0.4595, +0.5363]` | `0.000100` | `0.000000` | **Có** |
| `B5_hybrid_adaptive_rrf` vs `B1_keyword` | `+0.5114` | `[+0.4727, +0.5503]` | `0.000100` | `0.000000` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B1_keyword` | `+0.5266` | `[+0.4867, +0.5659]` | `0.000100` | `0.000000` | **Có** |
| `P2_dbsf_convex` vs `B1_keyword` | `+0.5545` | `[+0.5148, +0.5940]` | `0.000100` | `0.000000` | **Có** |
| `P3_lightweight_ltr` vs `B1_keyword` | `+0.5600` | `[+0.5199, +0.6003]` | `0.000100` | `0.000000` | **Có** |
| `B3_dense_vector` vs `B2_bm25f` | `-0.0072` | `[-0.0490, +0.0325]` | `0.724428` | `0.485775` | **Không** |
| `B4_hybrid_rrf_1_1` vs `B2_bm25f` | `+0.0267` | `[+0.0051, +0.0475]` | `0.013099` | `0.001599` | **Có** |
| `B5_hybrid_adaptive_rrf` vs `B2_bm25f` | `+0.0404` | `[+0.0214, +0.0595]` | `0.000100` | `0.000018` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B2_bm25f` | `+0.0556` | `[+0.0344, +0.0767]` | `0.000100` | `0.000000` | **Có** |
| `P2_dbsf_convex` vs `B2_bm25f` | `+0.0835` | `[+0.0617, +0.1059]` | `0.000100` | `0.000000` | **Có** |
| `P3_lightweight_ltr` vs `B2_bm25f` | `+0.0890` | `[+0.0683, +0.1106]` | `0.000100` | `0.000000` | **Có** |
| `B4_hybrid_rrf_1_1` vs `B3_dense_vector` | `+0.0340` | `[+0.0073, +0.0605]` | `0.012999` | `0.049373` | **Có** |
| `B5_hybrid_adaptive_rrf` vs `B3_dense_vector` | `+0.0477` | `[+0.0181, +0.0777]` | `0.002600` | `0.011544` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B3_dense_vector` | `+0.0629` | `[+0.0334, +0.0934]` | `0.000200` | `0.000091` | **Có** |
| `P2_dbsf_convex` vs `B3_dense_vector` | `+0.0908` | `[+0.0615, +0.1222]` | `0.000100` | `0.000000` | **Có** |
| `P3_lightweight_ltr` vs `B3_dense_vector` | `+0.0962` | `[+0.0628, +0.1312]` | `0.000100` | `0.000001` | **Có** |
| `B5_hybrid_adaptive_rrf` vs `B4_hybrid_rrf_1_1` | `+0.0137` | `[+0.0072, +0.0206]` | `0.000300` | `0.000016` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B4_hybrid_rrf_1_1` | `+0.0289` | `[+0.0174, +0.0414]` | `0.000100` | `0.000011` | **Có** |
| `P2_dbsf_convex` vs `B4_hybrid_rrf_1_1` | `+0.0568` | `[+0.0403, +0.0747]` | `0.000100` | `0.000000` | **Có** |
| `P3_lightweight_ltr` vs `B4_hybrid_rrf_1_1` | `+0.0623` | `[+0.0431, +0.0829]` | `0.000100` | `0.000000` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B5_hybrid_adaptive_rrf` | `+0.0152` | `[+0.0043, +0.0270]` | `0.009799` | `0.026799` | **Có** |
| `P2_dbsf_convex` vs `B5_hybrid_adaptive_rrf` | `+0.0431` | `[+0.0291, +0.0585]` | `0.000100` | `0.000000` | **Có** |
| `P3_lightweight_ltr` vs `B5_hybrid_adaptive_rrf` | `+0.0486` | `[+0.0317, +0.0665]` | `0.000100` | `0.000000` | **Có** |
| `P2_dbsf_convex` vs `P1_norm_attr_bm25f_rrf` | `+0.0279` | `[+0.0173, +0.0394]` | `0.000100` | `0.000002` | **Có** |
| `P3_lightweight_ltr` vs `P1_norm_attr_bm25f_rrf` | `+0.0334` | `[+0.0196, +0.0478]` | `0.000100` | `0.000027` | **Có** |
| `P3_lightweight_ltr` vs `P2_dbsf_convex` | `+0.0055` | `[-0.0056, +0.0165]` | `0.336166` | `0.217888` | **Không** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `P3_lightweight_ltr`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `E18` | `E_semantic_intent` | áo giữ ấm nhẹ nhàng mặc trời lạnh cho nam giới | `0.2342` | `0.2500` | `0.5000` | Áo giữ nhiệt nam Uniqlo HEATTECH Extra Warm cổ lọ |
| `E25` | `E_semantic_intent` | phụ kiện đựng đồ cá nhân nhỏ gọn khi dạo phố cho nữ | `0.2527` | `0.2500` | `0.3333` | Túi vải nhung rút dây đựng tai nghe và cáp sạc chống tr |
| `C35` | `C_unaccented_vn` | hop com giu nhiet | `0.3160` | `1.0000` | `0.6667` | Hộp cơm giữ nhiệt LocknLock LHC8031SLV 3 ngăn kèm đũa t |
| `E35` | `E_semantic_intent` | đồ ngủ trải giường thoáng mát mềm mịn cho phòng ngủ | `0.4131` | `0.3333` | `0.7273` | Bộ đồ ngủ pijama nữ lụa satin tay ngắn mềm mịn |
| `E26` | `E_semantic_intent` | dụng cụ nấu ăn ít dầu mỡ tốt cho sức khỏe gia đình | `0.4260` | `0.5000` | `1.0000` | Bình xịt dầu ăn thủy tinh 200ml phun sương mịn cho nồi  |
| `B45` | `B_specific_model` | Sữa chống nắng bí đao Cocoon | `0.4414` | `1.0000` | `1.0000` | Sữa chống nắng bí đao Cocoon 50ml SPF50+ PA++++ bảo vệ  |
| `B47` | `B_specific_model` | Sách Cha Giàu Cha Nghèo | `0.4414` | `1.0000` | `1.0000` | Sách Cha Giàu Cha Nghèo Tập 1 – Robert T. Kiyosaki |
| `E12` | `E_semantic_intent` | thiết bị phát nhạc di động mang đi dã ngoại ngoài trời bền bỉ | `0.4570` | `1.0000` | `0.6875` | Loa Bluetooth Anker Soundcore Select 4 Go siêu nhỏ chốn |
| `F15` | `F_constraint_esci` | ốp silicone bảo vệ hộp sạc tai nghe | `0.4590` | `1.0000` | `0.6667` | Ốp silicone bảo vệ hộp sạc chống sốc kèm móc khóa cho S |
| `D31` | `D_typo_shorthand` | den ban philip | `0.4710` | `1.0000` | `1.0000` | Đèn bàn học chống cận Philips Eyecare LED 7W cảm ứng 4  |
| `D40` | `D_typo_shorthand` | kcn cocoon bi dao | `0.4960` | `1.0000` | `1.0000` | Sữa chống nắng bí đao Cocoon 50ml SPF50+ PA++++ bảo vệ  |
| `D30` | `D_typo_shorthand` | bo noi elmch | `0.4969` | `1.0000` | `0.7500` | Bộ nồi chống dính Elmich Hera 3 món màu pastel dùng bếp |
