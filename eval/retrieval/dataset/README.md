# NAOH-IR-VN v1 — Vietnamese E-Commerce Retrieval Evaluation Dataset

Bộ dữ liệu chuẩn **BEIR** (`corpus.jsonl`, `queries.jsonl`, `qrels/{dev,test}.tsv`) dùng để đánh giá độc lập tầng **Retrieval** của `ecom-backend` (tách biệt hoàn toàn khỏi `ecom-agent`) theo thang liên quan phân bậc **Amazon ESCI**.

## Cấu trúc thư mục

```text
eval/retrieval/dataset/
├── corpus.jsonl        # 1.218 sản phẩm công khai (chụp cố định từ seed 03 + 05 + 06 + 08)
├── queries.jsonl       # 280 truy vấn tiếng Việt phân tầng (6 nhóm A–F, 10 danh mục)
├── qrels/
│   ├── dev.tsv         # 70 truy vấn (25%) — 2.701 cặp nhãn dương (dùng tinh chỉnh siêu tham số)
│   └── test.tsv        # 210 truy vấn (75%) — 7.550 cặp nhãn dương (khóa kín để đánh giá cuối)
├── manifest.json       # Thống kê chi tiết và mã kiểm toàn vẹn SHA-256
└── README.md
```

## Thang nhãn liên quan (ESCI Graded Relevance)

| Điểm | Nhãn | Định nghĩa |
| :---: | :--- | :--- |
| **3** | **Exact (E)** | Khớp chính xác loại sản phẩm mục tiêu và thỏa toàn bộ ràng buộc truy vấn (thương hiệu, dòng máy, thuộc tính, phân biệt sản phẩm chính vs. phụ kiện). |
| **2** | **Substitute (S)** | Sản phẩm thay thế cùng nhóm/công dụng (ví dụ khác hãng hoặc dòng gần kề). |
| **1** | **Complement (C)** | Phụ kiện hoặc sản phẩm bổ trợ đi kèm sản phẩm chính được hỏi. |
| **0** | **Irrelevant (I)** | Không liên quan *(lược bỏ khỏi file `.tsv` theo chuẩn BEIR)*. |

## Phân bố 280 truy vấn theo 6 nhóm & tập Dev/Test

| Nhóm truy vấn | Mô tả | Dev (25%) | Test (75%) | Tổng |
| :--- | :--- | :---: | :---: | :---: |
| `A_head_category` | Truy vấn danh mục ngắn 1–3 từ (kiểm tra sản phẩm chính thắng phụ kiện) | 10 | 30 | **40** |
| `B_specific_model` | Truy vấn thương hiệu / dòng máy cụ thể | 13 | 37 | **50** |
| `C_unaccented_vn` | Truy vấn tiếng Việt không dấu | 13 | 37 | **50** |
| `D_typo_shorthand` | Lỗi gõ chính tả, viết tắt (`kcn`, `srm`, `ip`), pha Anh–Việt | 11 | 34 | **45** |
| `E_semantic_intent` | Diễn đạt ý định/nhu cầu tự nhiên không khớp nguyên văn tên SP | 12 | 38 | **50** |
| `F_constraint_esci` | Đa ràng buộc thuộc tính & phân biệt chính–phụ kiện (ESCI khó) | 11 | 34 | **45** |
| **Tổng cộng** | **Phủ đều 10 danh mục gốc (27–29 câu / danh mục)** | **70** | **210** | **280** |

## Tóm tắt `qrels`

- Tổng số cặp có nhãn dương (`score ∈ {1, 2, 3}`): **10.251 cặp** (`2.551` Exact, `4.924` Substitute, `2.776` Complement).
- Mọi truy vấn (280/280) đều có ít nhất `1` sản phẩm Exact (trung vị `5` sản phẩm Exact / truy vấn).
- Gán nhãn vét cạn toàn catalog (`exhaustive catalog-wide ESCI judgment`) trên toàn bộ 1.218 sản phẩm nên không bị thiên lệch về bất kỳ bộ truy xuất đơn lẻ nào (BM25 hoặc Dense Vector).

## Quy ước sử dụng khi thực nghiệm

1. **Tạm dừng `data-simulation`** khi chạy đo trực tiếp trên `ecom-backend` để catalog trong PostgreSQL khớp 100% với `corpus.jsonl`.
2. **Chỉ dùng `qrels/dev.tsv`** (70 truy vấn) để chọn siêu tham số (trọng số RRF, ngưỡng Confidence Gate, số ứng viên Top-K).
3. **Chỉ dùng `qrels/test.tsv`** (210 truy vấn) để báo cáo bảng kết quả cuối cùng (`NDCG@5`, `NDCG@10`, `MRR@10`, `Recall@20`, `Latency P50/P95`, và kiểm định `Wilcoxon / Paired Bootstrap`).
