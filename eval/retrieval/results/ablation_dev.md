# Báo cáo Đánh giá Baseline Retrieval — `dev` (70 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T03:12:22Z`
- **Backend URL:** `in-process (cached openrouter/qwen/qwen3-embedding-8b)`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1218`)
- **Top-K đánh giá:** `20` | **Warm pass:** `True`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `B1_keyword` | `0.2846` | **`0.2345`** | `0.4143` | `0.2829` | `0.3012` | `0.2029` | `52.9%` | `2.5` | `2.9` | `2.5` |
| `B2_bm25f` | `0.7959` | **`0.7655`** | `0.9293` | `0.8504` | `0.8810` | `0.5800` | `0.0%` | `2.0` | `7.8` | `2.1` |
| `B3_dense_vector` | `0.7307` | **`0.7006`** | `0.8094` | `0.7797` | `0.8063` | `0.5314` | `0.0%` | `0.5` | `0.6` | `0.5` |
| `B4_hybrid_rrf_1_1` | `0.8123` | **`0.7744`** | `0.9136` | `0.8612` | `0.8916` | `0.5971` | `0.0%` | `2.8` | `8.8` | `2.9` |
| `B5_hybrid_adaptive_rrf` | `0.8300` | **`0.7842`** | `0.9136` | `0.8678` | `0.8986` | `0.6200` | `0.0%` | `3.1` | `8.6` | `3.3` |
| `P1_norm_attr_bm25f_rrf` | `0.8351` | **`0.7819`** | `0.9179` | `0.8729` | `0.9022` | `0.6343` | `0.0%` | `2.6` | `6.4` | `2.6` |
| `P2_dbsf_convex` | `0.8706` | **`0.8109`** | `0.9571` | `0.8873` | `0.9174` | `0.6514` | `0.0%` | `1.1` | `2.9` | `1.2` |
| `P3_lightweight_ltr` | `0.8816` | **`0.8182`** | `0.9726` | `0.8908` | `0.9225` | `0.6571` | `0.0%` | `2.1` | `3.8` | `2.2` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `B1_keyword` (NDCG@10 / R@20) | `B2_bm25f` (NDCG@10 / R@20) | `B3_dense_vector` (NDCG@10 / R@20) | `B4_hybrid_rrf_1_1` (NDCG@10 / R@20) | `B5_hybrid_adaptive_rrf` (NDCG@10 / R@20) | `P1_norm_attr_bm25f_rrf` (NDCG@10 / R@20) | `P2_dbsf_convex` (NDCG@10 / R@20) | `P3_lightweight_ltr` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `A_head_category` | 10 | `0.5781` / `0.5188` | `0.8763` / `0.8254` | `0.8818` / `0.8048` | `0.9156` / `0.8096` | `0.9183` / `0.8113` | `0.9072` / `0.8040` | `0.9351` / `0.8202` | `0.9322` / `0.8364` |
| `B_specific_model` | 13 | `0.5420` / `0.9167` | `0.7987` / `0.9936` | `0.7492` / `0.9808` | `0.7990` / `0.9936` | `0.7983` / `0.9936` | `0.7651` / `0.9936` | `0.7621` / `0.9936` | `0.8068` / `0.9936` |
| `C_unaccented_vn` | 13 | `0.0000` / `0.0000` | `0.7406` / `0.8380` | `0.4006` / `0.4256` | `0.6658` / `0.7997` | `0.7096` / `0.8068` | `0.7167` / `0.8228` | `0.7882` / `0.8485` | `0.7913` / `0.8408` |
| `D_typo_shorthand` | 11 | `0.0316` / `0.0455` | `0.7682` / `0.9093` | `0.5870` / `0.7479` | `0.7764` / `0.8670` | `0.7812` / `0.8933` | `0.7765` / `0.8837` | `0.8067` / `0.9019` | `0.8132` / `0.9212` |
| `E_semantic_intent` | 12 | `0.0462` / `0.0222` | `0.6006` / `0.5553` | `0.7985` / `0.7686` | `0.6817` / `0.7113` | `0.6830` / `0.7168` | `0.7107` / `0.7442` | `0.7455` / `0.7699` | `0.7304` / `0.7674` |
| `F_constraint_esci` | 11 | `0.2443` / `0.1759` | `0.8323` / `0.9818` | `0.8398` / `0.9818` | `0.8441` / `0.9818` | `0.8473` / `0.9818` | `0.8480` / `0.9818` | `0.8581` / `0.9818` | `0.8607` / `0.9818` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `B2_bm25f` vs `B1_keyword` | `+0.5310` | `[+0.4604, +0.6009]` | `0.000100` | `0.000000` | **Có** |
| `B3_dense_vector` vs `B1_keyword` | `+0.4661` | `[+0.3915, +0.5406]` | `0.000100` | `0.000000` | **Có** |
| `B4_hybrid_rrf_1_1` vs `B1_keyword` | `+0.5398` | `[+0.4735, +0.6061]` | `0.000100` | `0.000000` | **Có** |
| `B5_hybrid_adaptive_rrf` vs `B1_keyword` | `+0.5497` | `[+0.4829, +0.6159]` | `0.000100` | `0.000000` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B1_keyword` | `+0.5474` | `[+0.4779, +0.6164]` | `0.000100` | `0.000000` | **Có** |
| `P2_dbsf_convex` vs `B1_keyword` | `+0.5764` | `[+0.5053, +0.6468]` | `0.000100` | `0.000000` | **Có** |
| `P3_lightweight_ltr` vs `B1_keyword` | `+0.5837` | `[+0.5146, +0.6518]` | `0.000100` | `0.000000` | **Có** |
| `B3_dense_vector` vs `B2_bm25f` | `-0.0649` | `[-0.1367, +0.0041]` | `0.072293` | `0.279167` | **Không** |
| `B4_hybrid_rrf_1_1` vs `B2_bm25f` | `+0.0088` | `[-0.0291, +0.0481]` | `0.654135` | `0.479252` | **Không** |
| `B5_hybrid_adaptive_rrf` vs `B2_bm25f` | `+0.0187` | `[-0.0144, +0.0540]` | `0.285971` | `0.371089` | **Không** |
| `P1_norm_attr_bm25f_rrf` vs `B2_bm25f` | `+0.0164` | `[-0.0199, +0.0552]` | `0.398660` | `0.620687` | **Không** |
| `P2_dbsf_convex` vs `B2_bm25f` | `+0.0454` | `[+0.0118, +0.0799]` | `0.009199` | `0.012445` | **Có** |
| `P3_lightweight_ltr` vs `B2_bm25f` | `+0.0527` | `[+0.0222, +0.0854]` | `0.001000` | `0.001584` | **Có** |
| `B4_hybrid_rrf_1_1` vs `B3_dense_vector` | `+0.0737` | `[+0.0316, +0.1192]` | `0.001700` | `0.016747` | **Có** |
| `B5_hybrid_adaptive_rrf` vs `B3_dense_vector` | `+0.0836` | `[+0.0372, +0.1344]` | `0.001400` | `0.013728` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B3_dense_vector` | `+0.0813` | `[+0.0343, +0.1326]` | `0.001700` | `0.025527` | **Có** |
| `P2_dbsf_convex` vs `B3_dense_vector` | `+0.1103` | `[+0.0571, +0.1693]` | `0.000400` | `0.001282` | **Có** |
| `P3_lightweight_ltr` vs `B3_dense_vector` | `+0.1176` | `[+0.0634, +0.1770]` | `0.000100` | `0.000412` | **Có** |
| `B5_hybrid_adaptive_rrf` vs `B4_hybrid_rrf_1_1` | `+0.0098` | `[+0.0006, +0.0205]` | `0.051995` | `0.024012` | **Không** |
| `P1_norm_attr_bm25f_rrf` vs `B4_hybrid_rrf_1_1` | `+0.0075` | `[-0.0089, +0.0243]` | `0.376562` | `0.251614` | **Không** |
| `P2_dbsf_convex` vs `B4_hybrid_rrf_1_1` | `+0.0365` | `[+0.0115, +0.0625]` | `0.005099` | `0.003342` | **Có** |
| `P3_lightweight_ltr` vs `B4_hybrid_rrf_1_1` | `+0.0438` | `[+0.0210, +0.0675]` | `0.000200` | `0.000427` | **Có** |
| `P1_norm_attr_bm25f_rrf` vs `B5_hybrid_adaptive_rrf` | `-0.0023` | `[-0.0153, +0.0101]` | `0.723128` | `0.726929` | **Không** |
| `P2_dbsf_convex` vs `B5_hybrid_adaptive_rrf` | `+0.0267` | `[+0.0072, +0.0457]` | `0.005899` | `0.006387` | **Có** |
| `P3_lightweight_ltr` vs `B5_hybrid_adaptive_rrf` | `+0.0340` | `[+0.0172, +0.0508]` | `0.000100` | `0.000282` | **Có** |
| `P2_dbsf_convex` vs `P1_norm_attr_bm25f_rrf` | `+0.0290` | `[+0.0137, +0.0450]` | `0.000300` | `0.001036` | **Có** |
| `P3_lightweight_ltr` vs `P1_norm_attr_bm25f_rrf` | `+0.0363` | `[+0.0202, +0.0538]` | `0.000100` | `0.000250` | **Có** |
| `P3_lightweight_ltr` vs `P2_dbsf_convex` | `+0.0073` | `[-0.0069, +0.0224]` | `0.336666` | `0.550837` | **Không** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `P3_lightweight_ltr`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `E05` | `E_semantic_intent` | máy di động chụp ảnh đẹp màn hình mượt pin bền dùng hằng ngày | `0.2462` | `0.2500` | `0.2034` | Màn hình di động ASUS ZenScreen MB166C 15.6 inch USB-C |
| `E50` | `E_semantic_intent` | dụng cụ giữ mở trang sách rảnh tay ghi chép tránh mỏi cổ | `0.2863` | `1.0000` | `0.5000` | Giá đỡ sách đọc bài bằng gỗ điều chỉnh 5 góc nghiêng ch |
| `E10` | `E_semantic_intent` | phụ kiện kê cao máy tính xách tay cho đỡ mỏi cổ khi làm việc | `0.3441` | `1.0000` | `1.0000` | Giá đỡ laptop nhôm nguyên khối Ugreen nâng cao tản nhiệ |
| `C25` | `C_unaccented_vn` | tui deo cheo nu | `0.5181` | `1.0000` | `0.5000` | Túi đeo chéo nữ mini dáng hộp khóa xoay thanh lịch |
| `C34` | `C_unaccented_vn` | ghe cong thai hoc | `0.5665` | `1.0000` | `1.0000` | Ghế công thái học lưng lưới điều chỉnh |
| `B17` | `B_specific_model` | Áo sơ mi nam Routine | `0.5919` | `1.0000` | `1.0000` | Áo sơ mi nam Routine vải sợi tre tay dài chống nhăn |
| `D41` | `D_typo_shorthand` | kem duong b5 laroche | `0.6204` | `1.0000` | `1.0000` | Kem dưỡng phục hồi La Roche-Posay Cicaplast Baume B5+ 4 |
| `D32` | `D_typo_shorthand` | ghe ergonomic van phong | `0.6240` | `1.0000` | `1.0000` | Ghế công thái học lưng lưới điều chỉnh |
| `B21` | `B_specific_model` | Áo thun nữ Uniqlo AIRism | `0.6358` | `1.0000` | `1.0000` | Áo thun nữ Uniqlo AIRism Cotton dáng ngắn cổ tròn |
| `C50` | `C_unaccented_vn` | but chi bam ky thuat | `0.6610` | `1.0000` | `1.0000` | Bút chì bấm kỹ thuật 0.5mm thân kim loại trọng tâm thấp |
| `F05` | `F_constraint_esci` | máy tính bảng học tập kèm bút hoặc màn hình lớn | `0.6625` | `1.0000` | `1.0000` | Máy tính bảng Samsung Galaxy Tab S9 FE WiFi 128GB kèm b |
| `B13` | `B_specific_model` | Tai nghe JBL Tune 720BT | `0.6814` | `0.3333` | `1.0000` | Tai nghe chụp tai JBL Tune 520BT không dây pin 57 giờ |
