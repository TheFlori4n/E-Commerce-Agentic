# Báo cáo Đánh giá Baseline Retrieval — `dev` (70 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T13:11:06Z`
- **Backend URL:** `http://127.0.0.1:8000/api/v1`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1618`)
- **Top-K đánh giá:** `20` | **Warm pass:** `True`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `keyword` | `0.1609` | **`0.1516`** | `0.2229` | `0.2716` | `0.2748` | `0.1257` | `51.4%` | `65.4` | `97.4` | `65.9` |
| `bm25` | `0.7396` | **`0.7005`** | `0.9191` | `0.8441` | `0.8721` | `0.5457` | `0.0%` | `27.2` | `36.6` | `26.8` |
| `hybrid` | `0.7380` | **`0.7091`** | `0.8685` | `0.8720` | `0.8980` | `0.5657` | `0.0%` | `40.8` | `58.6` | `2282.8` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `keyword` (NDCG@10 / R@20) | `bm25` (NDCG@10 / R@20) | `hybrid` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: |
| `A_head_category` | 10 | `0.3006` / `0.4391` | `0.8455` / `0.8165` | `0.8064` / `0.8163` |
| `B_specific_model` | 13 | `0.3749` / `0.9167` | `0.7021` / `0.9936` | `0.6580` / `1.0000` |
| `C_unaccented_vn` | 13 | `0.0000` / `0.0000` | `0.7159` / `0.8310` | `0.6928` / `0.8228` |
| `D_typo_shorthand` | 11 | `0.0199` / `0.0455` | `0.7419` / `0.8987` | `0.7712` / `0.9040` |
| `E_semantic_intent` | 12 | `0.0328` / `0.0222` | `0.4543` / `0.5434` | `0.6280` / `0.7199` |
| `F_constraint_esci` | 11 | `0.1924` / `0.1759` | `0.7754` / `0.9818` | `0.7266` / `0.9636` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `bm25` vs `keyword` | `+0.5489` | `[+0.4904, +0.6081]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `keyword` | `+0.5575` | `[+0.4979, +0.6163]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `bm25` | `+0.0086` | `[-0.0281, +0.0455]` | `0.649035` | `0.891448` | **Không** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `hybrid`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `E50` | `E_semantic_intent` | dụng cụ giữ mở trang sách rảnh tay ghi chép tránh mỏi cổ | `0.2863` | `1.0000` | `0.4000` | Giá đỡ sách đọc bài bằng gỗ điều chỉnh 5 góc nghiêng ch |
| `E05` | `E_semantic_intent` | máy di động chụp ảnh đẹp màn hình mượt pin bền dùng hằng ngày | `0.2874` | `0.1667` | `0.1017` | Màn hình di động ASUS ZenScreen MB166C 15.6 inch USB-C  |
| `E10` | `E_semantic_intent` | phụ kiện kê cao máy tính xách tay cho đỡ mỏi cổ khi làm việc | `0.3441` | `1.0000` | `1.0000` | Giá đỡ laptop nhôm nguyên khối Ugreen nâng cao tản nhiệ |
| `B38` | `B_specific_model` | Giày chạy bộ ASICS | `0.3548` | `0.1250` | `1.0000` | Giày chạy bộ ASICS Magic Speed 3 tấm carbon bứt tốc thi |
| `D32` | `D_typo_shorthand` | ghe ergonomic van phong | `0.3928` | `0.5000` | `1.0000` | Ghế công thái học lưng lưới có tựa đầu và kê tay 3D chị |
| `C38` | `C_unaccented_vn` | tham yoga chong truot | `0.4743` | `0.5000` | `0.4000` | Thảm tập yoga TPE 2 lớp chống trượt dày 6mm kèm dây đeo |
| `C21` | `C_unaccented_vn` | ao khoac chong nang nu | `0.4940` | `0.5000` | `0.6667` | Áo khoác chống nắng nữ Uniqlo AIRism Mesh có mũ UPF50+  |
| `B25` | `B_specific_model` | Áo thun nữ Nike | `0.5074` | `1.0000` | `1.0000` | Áo thun nữ Nike Sportswear Essential phom rộng thoải má |
| `C25` | `C_unaccented_vn` | tui deo cheo nu | `0.5121` | `1.0000` | `1.0000` | Túi đeo chéo nữ mini dáng hộp khóa xoay thanh lịch |
| `B21` | `B_specific_model` | Áo thun nữ Uniqlo AIRism | `0.5207` | `1.0000` | `1.0000` | Áo thun nữ Uniqlo AIRism Cotton dáng ngắn cổ tròn |
| `E32` | `E_semantic_intent` | đèn chiếu sáng bàn học bảo vệ mắt chống cận thị | `0.5342` | `0.5000` | `1.0000` | Đèn bàn học chống cận Philips Eyecare LED 7W cảm ứng 4  |
| `C46` | `C_unaccented_vn` | sach tam ly hoc | `0.5587` | `0.5000` | `0.3636` | Lốc 5 quyển vở học sinh 200 trang khổ B5 giấy trắng tự  |
