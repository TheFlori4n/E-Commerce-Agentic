# Câu hỏi bảo vệ khóa luận NAOH — bộ câu hỏi và gợi ý trả lời

> Tài liệu ôn tập dựa trên README, mã nguồn/báo cáo hiện có trong repository và tài liệu kỹ thuật sơ cấp được liên kết bên dưới. Các gợi ý là khung để trình bày; số liệu benchmark cần đối chiếu đúng báo cáo và dữ liệu thô khi trả lời. Ngày nghiên cứu: 2026-12-11.

## 1. Tóm tắt đề tài và kiến trúc

**Hỏi: Đề tài giải quyết vấn đề gì, đóng góp chính là gì?**  
**Gợi ý trả lời:** NAOH là sàn thương mại điện tử đa nhà bán tích hợp bốn mảng có phối hợp: backend giao dịch và frontend; hybrid search tiếng Việt; trợ lý hội thoại theo vai trò có HITL; hệ gợi ý và vòng đời MLOps. Nêu vấn đề cụ thể thay vì chỉ liệt kê stack: tìm kiếm keyword cũ không tốt với truy vấn không dấu/ngữ nghĩa; thao tác ghi qua AI cần kiểm soát; mô hình gợi ý cần đánh giá theo thời gian và triển khai/rollback có chủ đích. Phạm vi và kiến trúc được mô tả trong [README](../../README.md#1-tổng-quan-hệ-thống).

**Hỏi: Vì sao tách bốn service thay vì làm một ứng dụng nguyên khối? Trade-off là gì?**  
**Gợi ý trả lời:** Các miền nghiệp vụ, agent và recommendation có vòng đời và loại tải khác nhau; service recommendation và agent truy cập nghiệp vụ qua HTTP, không đọc thẳng Commerce DB. Tách biệt làm rõ ranh giới quyền và cho phép worker độc lập, nhưng tạo thêm độ trễ, vận hành, xác thực liên dịch vụ, lỗi mạng và yêu cầu observability. Chỉ tuyên bố các lợi ích đúng trong repo; thừa nhận distributed system không tự động tốt hơn monolith.

**Hỏi: Luồng tin cậy giữa frontend, backend, agent và recommendation như thế nào?**  
**Gợi ý trả lời:** Backend là nguồn chân lý cho vai trò, quyền sở hữu, trạng thái tồn kho/duyệt. Assistant Gateway xác thực quyền trước khi proxy sang agent; hành động HITL execute dùng JWT của người dùng. Recommendation chỉ nhận danh sách ID sản phẩm mua, trả ứng viên; backend tái kiểm tra trạng thái hiển thị, shop và tồn kho hiện hành. Xem [README phần ranh giới tin cậy](../../README.md#22-ranh-giới-trách-nhiệm-và-vùng-tin-cậy).

## 2. Backend thương mại, giao dịch và dữ liệu

**Hỏi: Làm sao tránh bán vượt tồn kho khi nhiều checkout đồng thời?**  
**Gợi ý trả lời:** Mô tả transaction checkout: khóa hàng tồn kho bằng `SELECT ... FOR UPDATE`, kiểm tra khả dụng và tăng reserved trong transaction, giải phóng khi hủy, trừ kho thực theo trạng thái giao hàng. PostgreSQL xác nhận `FOR UPDATE` khóa các hàng đã chọn để ngăn các giao dịch khác sửa/xóa/khóa chúng tới hết transaction [PostgreSQL Explicit Locking](https://www.postgresql.org/docs/current/explicit-locking.html). Tránh nói khóa này ngăn mọi kiểu race toàn cục; phải xem phạm vi transaction và mọi đường ghi inventory.

**Hỏi: `quote_token` và `idempotency_key` giải quyết hai vấn đề gì khác nhau?**  
**Gợi ý trả lời:** Quote token kiểm tra giá/tồn có đổi từ lúc báo giá; idempotency key chống tạo đơn trùng khi client retry request. Cùng với khóa DB, chúng bảo vệ ba lớp khác nhau: tính hợp lệ của quote, tính lặp request, và đồng bộ tồn. Có thể hỏi thêm về lưu/unique constraint của key, phạm vi user/cart, hết hạn quote và hành vi khi cùng key nhưng payload khác — hãy chỉ rõ theo triển khai thực tế, không suy diễn từ tên.

**Hỏi: Vì sao đơn tổng tách thành `orders → shop_orders → order_items`?**  
**Gợi ý trả lời:** Một checkout có thể gồm nhiều gian hàng; mỗi shop cần luồng fulfillment/trạng thái riêng, trong khi khách có một đơn tổng. `order_items` lưu snapshot thông tin giá/SKU/thuộc tính để lịch sử không thay đổi theo catalog sau này. Dẫn [README mục giao dịch](../../README.md#118-cơ-chế-độ-tin-cậy-giao-dịch-tồn-kho--bảo-mật).

## 3. Tìm kiếm lai tiếng Việt

**Hỏi: Tại sao kết hợp lexical/BM25F và vector thay vì chỉ dùng embedding?**  
**Gợi ý trả lời:** Keyword/BM25F mạnh ở tên hãng, SKU, từ chính xác và xử lý biến thể bỏ dấu/fuzzy; vector bắt quan hệ ngữ nghĩa diễn đạt khác từ. Hệ thống hợp nhất thứ hạng, không cộng trực tiếp điểm thô vốn ở thang đo khác nhau. Báo cáo đo trên 20 truy vấn/1.298 sản phẩm: `keyword` NDCG@5 0,1958; `bm25` 0,8253; `hybrid` 0,9251; kết quả là bằng chứng trên tập benchmark cụ thể, không phải bảo đảm tổng quát [báo cáo retrieval](hybrid-retrieval-bm25f-report.md).

**Hỏi: RRF hoạt động thế nào, vì sao dùng hằng số 60?**  
**Gợi ý trả lời:** RRF cộng nghịch đảo hạng từ từng danh sách (`1/(k+rank)`; bản weighted còn nhân trọng số từng nhánh), nên chỉ cần thứ hạng thay vì hiệu chỉnh thang điểm lexical và cosine. Bài gốc SIGIR 2009 định nghĩa công thức và báo cáo chọn `k=60` trong pilot, giữ nguyên khi validation [bài gốc Cormack, Clarke & Büttcher](https://dl.acm.org/doi/pdf/10.1145/1571941.1572114). Trong triển khai hiện tại, trọng số thích nghi theo dạng chữ/độ dài; cần phân biệt đó là lựa chọn thiết kế của dự án chứ không phải công thức gốc.

**Hỏi: HNSW có nghĩa là kết quả nearest-neighbor chính xác tuyệt đối không?**  
**Gợi ý trả lời:** Không nên khẳng định vậy: HNSW là approximate nearest neighbor, đánh đổi recall với tốc độ. `pgvector` hỗ trợ HNSW với operator class cosine; tài liệu nêu `m`/`ef_construction` và `ef_search` điều chỉnh recall/tốc độ, đồng thời filter được áp dụng sau index scan nên điều kiện lọc có thể làm giảm số kết quả phù hợp [pgvector README chính chủ](https://github.com/pgvector/pgvector#hnsw). Trình bày cách hệ thống áp dụng filter/hydration, fallback khi embedding timeout, và giới hạn dữ liệu/benchmark.

**Hỏi: Vì sao benchmark có nhiều nhóm truy vấn? Dataset/nhãn relevance có thể thiên lệch ra sao?**  
**Gợi ý trả lời:** Bộ hiện tại có truy vấn head category, model cụ thể, tiếng Việt không dấu, lỗi gõ và ý định ngữ nghĩa; relevance phân bậc gán trên catalog hiện có. Nêu rõ 20 query, 1.298 sản phẩm, `k=5`, cách gán nhãn, và rằng bộ nhỏ/nhãn do nhóm tạo có thể thiên lệch theo catalog và kỳ vọng nhóm. Hỏi phản biện sẽ quan tâm test set độc lập, độ đồng thuận người gán nhãn, query thật, confidence interval và cách tránh điều chỉnh thuật toán trực tiếp theo benchmark.

**Hỏi: Cache embedding query có thể trả sai không? Khi nào cache không áp dụng?**  
**Gợi ý trả lời:** Cache phải phân biệt model/dimensions/query đã chuẩn hóa và có TTL/eviction; chỉ cache kết quả thành công, không cache lỗi. Filter/sort/page không đổi vector query nên có thể tái sử dụng embedding nhưng vẫn phải chạy lọc/ranking phù hợp. Nêu tác động invalidation khi đổi model/dimensions, concurrency/singleflight, và giới hạn cache in-process (không chia sẻ giữa nhiều worker).

## 4. AI Assistant, tool calling và HITL

**Hỏi: LLM có quyền trực tiếp ghi dữ liệu không? Nếu không, luồng xác nhận ra sao?**  
**Gợi ý trả lời:** Không: `propose_*` chỉ tạo `pending_action`; giao diện hiển thị thẻ xác nhận; khi người dùng xác nhận thì backend gateway kiểm tra mode/quyền, rồi ActionExecutor gọi thao tác bằng JWT của chính user. Không lấy việc model “nói đã làm” làm bằng chứng hành động đã thực hiện. Nêu xử lý pending action cũ, replay, quyền sở hữu và kiểm tra lại trạng thái khi execute theo mã thực tế. Mô tả trong [README mục HITL](../../README.md#203-cơ-chế-human-in-the-loop-hitl-chống-ảo-giác-và-vệ-sinh-pii).

**Hỏi: Strict JSON Schema/function calling đảm bảo hệ thống an toàn hay câu trả lời đúng không?**  
**Gợi ý trả lời:** Không. Strict mode giúp đối số tool tuân schema; không xác minh sự thật nghiệp vụ, quyền truy cập hay an toàn của nội dung. OpenAI yêu cầu strict schema có `additionalProperties: false` và mọi field nằm trong `required` (field optional biểu diễn nullable) [OpenAI Function Calling](https://platform.openai.com/docs/guides/function-calling#strict-mode). Backend vẫn cần validate input, authorize, grounding/hydration và xác nhận người dùng.

**Hỏi: Làm sao giảm prompt injection, hallucination và rò rỉ dữ liệu?**  
**Gợi ý trả lời:** Đây là nhiều lớp chứ không có một prompt thần kỳ: scope/guardrail, tập tool giới hạn theo role/intent, backend authorization, tool output grounded, chỉ hydrate UUID đã được xác minh, sanitizer PII và telemetry masking. Nêu giới hạn: prompt defense không thay thế authorization; test eval không chứng minh không thể tấn công. NIST AI RMF coi validity/reliability, safety, security/resilience, transparency, privacy và fairness là các khía cạnh cần cân bằng theo ngữ cảnh; theo dõi/kiểm thử liên tục có vai trò trong đánh giá [NIST AI RMF 1.0](https://nvlpubs.nist.gov/nistpubs/ai/nist.ai.100-1.pdf).

**Hỏi: Vì sao có cả tool-call score, rule grader và LLM-as-a-Judge?**  
**Gợi ý trả lời:** Rule grader đo điều kiện xác định như grounding, tool/filter, safety boundary; judge bổ sung đánh giá ngữ nghĩa faithfulness/relevance/policy; human calibration là đối chứng người. Báo cáo hiện tại ghi rõ Tầng 1 và cross-model Tầng 2; trình bày kết quả từng tầng, tránh chỉ nêu một điểm tổng hợp. Judge khác model giảm một kiểu tự chấm nhưng vẫn có thiên lệch, biến thiên và phụ thuộc rubric; cần hiệu chuẩn với người và công bố lỗi/timeout/denominator [báo cáo hợp nhất](final-comprehensive-evaluation-report.md).

## 5. Recommendation và MLOps

**Hỏi: Hệ gợi ý dùng collaborative filtering hay content-based?**  
**Gợi ý trả lời:** Hệ thống là item-to-item hybrid: co-purchase từ giỏ đơn `DELIVERED` kết hợp content similarity TF-IDF/cosine; điểm mặc định là `0.7 × co-purchase + 0.3 × content`, chuyển content-only khi không có bằng chứng co-purchase dương. `TfidfVectorizer` biến văn bản thành ma trận TF-IDF và cosine similarity là normalized dot product [scikit-learn TfidfVectorizer](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html), [cosine_similarity](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html). Đây không phải mô hình deep learning; nêu lý do phù hợp dữ liệu purchase-only và khả năng giải thích.

**Hỏi: Vì sao chỉ dùng đơn đã giao và không dùng clickstream?**  
**Gợi ý trả lời:** Hạn chế nhãn nhiễu từ đơn chưa hoàn tất/hủy; bảo vệ phạm vi dữ liệu đầu vào và tránh phụ thuộc tracking clickstream. Đổi lại, dữ liệu thưa hơn và cold-start nặng hơn; backend fallback popularity khi thiếu lịch sử/model. Dữ liệu `user_id` dùng offline temporal eval nhưng không xuất hiện ở serving theo mô tả repository [README](../../README.md#224-hệ-gợi-ý-sản-phẩm--vòng-đời-mlops-ecom-recommendation).

**Hỏi: Vì sao split theo thời gian 80/20 thay vì random split?**  
**Gợi ý trả lời:** Muốn mô phỏng dự đoán tương lai từ lịch sử quá khứ và hạn chế thông tin tương lai rò vào train. Tập kiểm thử giữ nguyên toàn bộ giỏ trong một tập. Nêu rõ hạn chế của kết quả offline: split thời gian vẫn chưa bằng thử nghiệm online/A-B test; cần theo dõi drift, coverage và các phân khúc người dùng/sản phẩm.

**Hỏi: Training thành công có tự động deploy không? Vì sao có registry/rollback?**  
**Gợi ý trả lời:** Không tự động; admin xem metric rồi kích hoạt rõ ràng. Artifact phiên bản hóa lưu riêng, worker xử lý job, health readiness đòi active model hợp lệ, và có thể rollback. Điều này tách training khỏi production decision và giảm blast radius; nêu nhu cầu kiểm tra artifact compatibility, provenance và giám sát sau deploy.

## 6. Thực nghiệm, độ tin cậy và câu hỏi tổng hợp

**Hỏi: Làm thế nào tái lập và đánh giá đáng tin cậy các con số?**  
**Gợi ý trả lời:** Chỉ ra commit/version, cấu hình model/prompt, dataset snapshot, query/cases, số lần lặp `k`, concurrency, warm/cold, phần cứng/upstream, mã grader, dữ liệu thô và cách tính metric. Báo cáo tổng hợp có 83 kịch bản × 3 lần lặp, nhưng có trace/judge/timeout thiếu ở một số trường hợp; luôn báo mẫu số, complete-case và failure chứ không chỉ pass rate. Các con số trong repo là phép đo thực nghiệm tại một cấu hình, không là đảm bảo chung [báo cáo hợp nhất](final-comprehensive-evaluation-report.md).

**Hỏi: Vì sao cần P50 lẫn P95?**  
**Gợi ý trả lời:** Median cho trải nghiệm điển hình, P95 làm rõ tail latency; mean có thể che phân phối lệch. Với hệ dịch vụ, phân biệt latency thành công và lỗi. Google SRE khuyến nghị latency, traffic, errors, saturation là bốn golden signals và lưu ý đo percentiles để nhìn tỷ lệ request chậm [Google SRE — Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/).

**Hỏi: Điểm yếu lớn nhất, giới hạn và bước tiếp theo?**  
**Gợi ý trả lời:** Trả lời trung thực theo artefact hiện tại: benchmark IR thủ công có quy mô nhỏ; eval LLM phụ thuộc upstream/mô hình và có biến thiên; dữ liệu recommendation purchase-only sparse; vận hành nhiều service thêm độ phức tạp; HNSW approximate; cần A/B test, tập truy vấn/nhãn độc lập lớn hơn, human calibration và đo tải/saturation. Chọn 2–3 ưu tiên, xác định metric để biết cải thiện, không tuyên bố đã giải quyết nếu chưa có bằng chứng.

**Hỏi: Nếu chỉ được demo một luồng, chọn luồng nào?**  
**Gợi ý trả lời:** Chọn một luồng thể hiện ranh giới hệ thống: truy vấn tiếng Việt không dấu/ý định → so sánh keyword/BM25/hybrid; hoặc hội thoại hỏi thông tin → đề xuất thao tác → người dùng xác nhận → backend authorize/execute. Cho thấy cả kết quả, nguồn dữ liệu, metric hoặc log và trường hợp thất bại/fallback.

---

## Nguồn dự án đã đối chiếu

- [README tổng quan/kiến trúc/chức năng](../../README.md)
- [Báo cáo benchmark Hybrid Retrieval](hybrid-retrieval-bm25f-report.md)
- [Báo cáo đánh giá hợp nhất](final-comprehensive-evaluation-report.md)
- [Chỉ mục báo cáo đánh giá và raw data](README.md)

## Tài liệu sơ cấp ngoài repository

1. PostgreSQL, *Explicit Locking*: https://www.postgresql.org/docs/current/explicit-locking.html
2. OpenAI, *Function calling — strict mode*: https://platform.openai.com/docs/guides/function-calling#strict-mode
3. pgvector project, *README — HNSW*: https://github.com/pgvector/pgvector#hnsw
4. Cormack, Clarke & Büttcher, *Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods*, SIGIR 2009: https://dl.acm.org/doi/pdf/10.1145/1571941.1572114
5. NIST, *Artificial Intelligence Risk Management Framework (AI RMF 1.0)*: https://nvlpubs.nist.gov/nistpubs/ai/nist.ai.100-1.pdf
6. scikit-learn, *TfidfVectorizer*: https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html
7. scikit-learn, *cosine_similarity*: https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html
8. Google SRE, *Monitoring Distributed Systems*: https://sre.google/sre-book/monitoring-distributed-systems/
