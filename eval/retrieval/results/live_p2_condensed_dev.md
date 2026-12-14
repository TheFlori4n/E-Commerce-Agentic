# Báo cáo Đánh giá Baseline Retrieval — `dev` (70 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T13:21:23Z`
- **Backend URL:** `http://127.0.0.1:8000/api/v1`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1618`)
- **Top-K đánh giá:** `20` | **Warm pass:** `False`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `keyword` | `0.2401` | **`0.1973`** | `0.3421` | `0.2745` | `0.2790` | `0.1657` | `52.9%` | `68.3` | `97.7` | `68.3` |
| `bm25` | `0.8255` | **`0.7650`** | `0.9367` | `0.8600` | `0.8897` | `0.6200` | `0.0%` | `29.6` | `45.7` | `29.6` |
| `hybrid` | `0.8659` | **`0.8111`** | `0.9571` | `0.8882` | `0.9174` | `0.6457` | `0.0%` | `40.3` | `55.0` | `40.3` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `keyword` (NDCG@10 / R@20) | `bm25` (NDCG@10 / R@20) | `hybrid` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: |
| `A_head_category` | 10 | `0.3900` / `0.4600` | `0.8941` / `0.8165` | `0.9311` / `0.8308` |
| `B_specific_model` | 13 | `0.4863` / `0.9167` | `0.7473` / `0.9936` | `0.7698` / `1.0000` |
| `C_unaccented_vn` | 13 | `0.0000` / `0.0000` | `0.7559` / `0.8508` | `0.7817` / `0.8485` |
| `D_typo_shorthand` | 11 | `0.0316` / `0.0455` | `0.7619` / `0.8987` | `0.8065` / `0.9040` |
| `E_semantic_intent` | 12 | `0.0462` / `0.0222` | `0.6128` / `0.6147` | `0.7387` / `0.7577` |
| `F_constraint_esci` | 11 | `0.2443` / `0.1759` | `0.8483` / `0.9818` | `0.8690` / `0.9818` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `bm25` vs `keyword` | `+0.5677` | `[+0.5019, +0.6326]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `keyword` | `+0.6138` | `[+0.5498, +0.6759]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `bm25` | `+0.0461` | `[+0.0209, +0.0723]` | `0.000300` | `0.002765` | **Có** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `hybrid`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `E50` | `E_semantic_intent` | dụng cụ giữ mở trang sách rảnh tay ghi chép tránh mỏi cổ | `0.2895` | `1.0000` | `0.5000` | Giá đỡ sách đọc bài bằng gỗ điều chỉnh 5 góc nghiêng ch |
| `E05` | `E_semantic_intent` | máy di động chụp ảnh đẹp màn hình mượt pin bền dùng hằng ngày | `0.3953` | `0.2500` | `0.1695` | Màn hình di động ASUS ZenScreen MB166C 15.6 inch USB-C |
| `E10` | `E_semantic_intent` | phụ kiện kê cao máy tính xách tay cho đỡ mỏi cổ khi làm việc | `0.4436` | `1.0000` | `1.0000` | Giá đỡ laptop nhôm nguyên khối Ugreen nâng cao tản nhiệ |
| `C25` | `C_unaccented_vn` | tui deo cheo nu | `0.5121` | `1.0000` | `1.0000` | Túi đeo chéo nữ mini dáng hộp khóa xoay thanh lịch |
| `C46` | `C_unaccented_vn` | sach tam ly hoc | `0.5645` | `0.5000` | `0.3636` | Lốc 5 quyển vở học sinh 200 trang khổ B5 giấy trắng tự  |
| `C34` | `C_unaccented_vn` | ghe cong thai hoc | `0.5665` | `1.0000` | `1.0000` | Ghế công thái học lưng lưới điều chỉnh |
| `B17` | `B_specific_model` | Áo sơ mi nam Routine | `0.5919` | `1.0000` | `1.0000` | Áo sơ mi nam Routine Cuban cổ mở tay ngắn họa tiết tối  |
| `D32` | `D_typo_shorthand` | ghe ergonomic van phong | `0.6161` | `1.0000` | `1.0000` | Ghế công thái học lưng lưới có tựa đầu và kê tay 3D chị |
| `B25` | `B_specific_model` | Áo thun nữ Nike | `0.6239` | `1.0000` | `1.0000` | Áo thun nữ Nike Sportswear Essential phom rộng thoải má |
| `F05` | `F_constraint_esci` | máy tính bảng học tập kèm bút hoặc màn hình lớn | `0.6282` | `1.0000` | `1.0000` | Máy tính bảng Samsung Galaxy Tab S9 FE WiFi 128GB kèm b |
| `B21` | `B_specific_model` | Áo thun nữ Uniqlo AIRism | `0.6423` | `1.0000` | `1.0000` | Áo thun nữ Uniqlo AIRism Cotton dáng ngắn cổ tròn |
| `C38` | `C_unaccented_vn` | tham yoga chong truot | `0.6821` | `1.0000` | `0.4000` | Thảm yoga TPE chống trượt 6mm |
