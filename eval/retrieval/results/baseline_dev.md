# Báo cáo Đánh giá Baseline Retrieval — `dev` (70 truy vấn)

- **Thời điểm chạy (UTC):** `2026-12-14T02:24:32Z`
- **Backend URL:** `http://127.0.0.1:8000/api/v1`
- **Dataset:** `D:\1_IUH\KLTN\KLTN_Code\eval\retrieval\dataset` (`1218` sản phẩm trong `corpus.jsonl`, live DB total: `1618`)
- **Top-K đánh giá:** `20` | **Warm pass:** `True`

## 1. Bảng tổng hợp các phương pháp Baseline

| Phương pháp | NDCG@5 | NDCG@10 | MRR@10 | Recall@20 | Recall_cap@20 | Precision@5 | Zero-Result | Warm P50 (ms) | Warm P95 (ms) | Cold P50 (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `keyword` | `0.2401` | **`0.1973`** | `0.3421` | `0.2745` | `0.2790` | `0.1657` | `52.9%` | `54.8` | `70.8` | `60.0` |
| `bm25` | `0.8020` | **`0.7649`** | `0.9293` | `0.8552` | `0.8858` | `0.5857` | `0.0%` | `23.4` | `47.2` | `21.9` |
| `hybrid` | `0.8274` | **`0.7820`** | `0.9295` | `0.8800` | `0.9105` | `0.6114` | `0.0%` | `200.2` | `377.0` | `1576.2` |

## 2. Phân rã `NDCG@10` / `Recall@20` theo 6 nhóm truy vấn

| Nhóm truy vấn | Số câu | `keyword` (NDCG@10 / R@20) | `bm25` (NDCG@10 / R@20) | `hybrid` (NDCG@10 / R@20) |
| :--- | :---: | :---: | :---: | :---: |
| `A_head_category` | 10 | `0.3900` / `0.4600` | `0.8721` / `0.8254` | `0.8796` / `0.8319` |
| `B_specific_model` | 13 | `0.4863` / `0.9167` | `0.7959` / `0.9936` | `0.7716` / `0.9936` |
| `C_unaccented_vn` | 13 | `0.0000` / `0.0000` | `0.7529` / `0.8543` | `0.7402` / `0.8485` |
| `D_typo_shorthand` | 11 | `0.0316` / `0.0455` | `0.7729` / `0.9093` | `0.7900` / `0.8987` |
| `E_semantic_intent` | 12 | `0.0462` / `0.0222` | `0.5875` / `0.5654` | `0.6869` / `0.7206` |
| `F_constraint_esci` | 11 | `0.2443` / `0.1759` | `0.8306` / `0.9818` | `0.8507` / `0.9818` |

## 3. Kiểm định ý nghĩa thống kê trên `NDCG@10`

| So sánh | Δ NDCG@10 | 95% Bootstrap CI | Bootstrap p-value | Wilcoxon p-value | Có ý nghĩa ($p<0.05$) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `bm25` vs `keyword` | `+0.5676` | `[+0.5015, +0.6338]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `keyword` | `+0.5847` | `[+0.5230, +0.6467]` | `0.000100` | `0.000000` | **Có** |
| `hybrid` vs `bm25` | `+0.0171` | `[-0.0201, +0.0538]` | `0.361064` | `0.206486` | **Không** |

## 4. Phân tích lỗi — 12 truy vấn điểm thấp nhất trên `hybrid`

| QID | Nhóm | Truy vấn | NDCG@10 | MRR@10 | Recall@20 | Top-1 trả về |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `E50` | `E_semantic_intent` | dụng cụ giữ mở trang sách rảnh tay ghi chép tránh mỏi cổ | `0.2837` | `1.0000` | `0.5000` | Giá đỡ sách đọc bài bằng gỗ điều chỉnh 5 góc nghiêng ch |
| `E05` | `E_semantic_intent` | máy di động chụp ảnh đẹp màn hình mượt pin bền dùng hằng ngày | `0.2966` | `0.2000` | `0.2203` | Màn hình di động 15.6 inch USB-C |
| `E10` | `E_semantic_intent` | phụ kiện kê cao máy tính xách tay cho đỡ mỏi cổ khi làm việc | `0.3441` | `1.0000` | `1.0000` | Giá đỡ laptop nhôm nguyên khối Ugreen nâng cao tản nhiệ |
| `C34` | `C_unaccented_vn` | ghe cong thai hoc | `0.3928` | `0.5000` | `1.0000` | Gối ngủ công thái học Memory Foam nâng đỡ đốt sống cổ |
| `A01` | `A_head_category` | điện thoại | `0.4252` | `1.0000` | `0.2203` | Điện thoại phổ thông KeyTalk 4G |
| `B34` | `B_specific_model` | Đèn bàn học Philips | `0.4969` | `1.0000` | `1.0000` | Đèn bàn học chống cận Philips Eyecare LED 7W cảm ứng 4  |
| `C25` | `C_unaccented_vn` | tui deo cheo nu | `0.5121` | `1.0000` | `1.0000` | Túi đeo chéo nữ mini |
| `F05` | `F_constraint_esci` | máy tính bảng học tập kèm bút hoặc màn hình lớn | `0.5458` | `1.0000` | `1.0000` | Máy tính bảng Samsung Galaxy Tab S9 FE WiFi 128GB kèm b |
| `D32` | `D_typo_shorthand` | ghe ergonomic van phong | `0.5665` | `1.0000` | `1.0000` | Ghế công thái học lưng lưới có tựa đầu và kê tay 3D chị |
| `B17` | `B_specific_model` | Áo sơ mi nam Routine | `0.5919` | `1.0000` | `1.0000` | Áo sơ mi nam Routine Cuban cổ mở tay ngắn họa tiết tối  |
| `C21` | `C_unaccented_vn` | ao khoac chong nang nu | `0.6000` | `1.0000` | `1.0000` | Áo khoác nữ chống nắng UV |
| `D45` | `D_typo_shorthand` | giay note sticky | `0.6240` | `1.0000` | `1.0000` | Bộ 6 xấp giấy ghi chú Sticky Notes 76x76mm màu pastel k |
