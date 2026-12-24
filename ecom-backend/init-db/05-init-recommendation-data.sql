-- =============================================================================
-- Synthetic recommendation/recommender dataset for local demo and integration tests.
--
-- Run after 01-init.sql, 02-init_mock.sql, 03-init_mock.sql, and (if used)
-- 04-init_mock_ml.sql. The script intentionally requires the 10 demo shops,
-- 10 demo root categories, demo brands, and CUSTOMER role created by 03-init_mock.sql.
-- It adds namespaced synthetic customers, 8 child categories, 108 products
-- (96 eligible + 12 deliberately ineligible), variants/inventory, and 400
-- marketplace checkouts. Of the checkouts, 320 are fully delivered, 20 are
-- mixed delivered/cancelled across shops, and 60 have no delivered shop order.
-- Customers 1..60 have regular history, 61..70 have two delivered checkouts,
-- and 71..80 have no delivered checkouts (cold-start coverage).
-- Thus 340 checkouts have at least one delivered shop order; only those
-- delivered shop-order lines should be exported to recommender.
--
-- No wishlist/click/cart events are required by the current recommender algorithms.
-- All user accounts are synthetic; no real customer data is included.
-- Re-running is idempotent for the rows owned by this seed namespace.
-- =============================================================================

BEGIN;

-- Stable synthetic customers. Existing demo users and role data are not changed.
INSERT INTO users (
    id, email, phone, password_hash, full_name, status,
    email_verified_at, created_at, updated_at
)
SELECT
    ('00000005-0000-0000-0001-' || lpad(n::text, 12, '0'))::uuid,
    'recommender.demo.customer.' || lpad(n::text, 3, '0') || '@synthetic.invalid',
    '098500' || lpad(n::text, 6, '0'),
    '$argon2id$v=19$m=65536,t=3,p=4$wij5/HQQzPArA1RgaQogcg$dazDD7SwhqHyNXiV7xPJrQF7kAs6Wxl9vVMsst/NhdI',
    (ARRAY['Nguyễn','Trần','Lê','Phạm','Hoàng','Vũ','Võ','Đặng','Bùi','Đỗ'])[((n - 1) % 10) + 1] || ' ' ||
    (ARRAY['Văn','Thị','Minh','Gia','Thanh','Ngọc','Quốc','Thu'])[(((n - 1) / 10) % 8) + 1] || ' ' ||
    (ARRAY['An','Bình','Châu','Dũng','Hà','Hải','Hưng','Khánh','Lâm','Linh','Long','Mai','Nam','Nga','Phúc','Quân'])[((n - 1) % 16) + 1],
    'active',
    NOW() - INTERVAL '100 days',
    NOW() - INTERVAL '100 days',
    NOW() - INTERVAL '100 days'
FROM generate_series(1, 80) AS g(n)
ON CONFLICT (id) DO UPDATE SET full_name = EXCLUDED.full_name, updated_at = NOW();

INSERT INTO user_roles (user_id, role_id)
SELECT u.id, r.id
FROM generate_series(1, 80) AS g(n)
JOIN users u
  ON u.id = ('00000005-0000-0000-0001-' || lpad(g.n::text, 12, '0'))::uuid
JOIN roles r ON r.code = 'CUSTOMER'
ON CONFLICT (user_id, role_id) DO NOTHING;

-- Eight specific child categories under the existing demo root categories.
-- Group pairs below are intentionally complementary: 1/2, 3/4, 5/6, 7/8.
INSERT INTO categories (id, parent_id, name, slug, is_active)
VALUES
 ('00000005-0000-0000-0005-000000000001','00000003-0000-0000-0005-000000000001','Điện thoại thông minh','dien-thoai-thong-minh',TRUE),
 ('00000005-0000-0000-0005-000000000002','00000003-0000-0000-0005-000000000001','Ốp lưng và phụ kiện điện thoại','op-lung-phu-kien-dien-thoai',TRUE),
 ('00000005-0000-0000-0005-000000000003','00000003-0000-0000-0005-000000000002','Laptop văn phòng','laptop-van-phong',TRUE),
 ('00000005-0000-0000-0005-000000000004','00000003-0000-0000-0005-000000000002','Chuột máy tính','chuot-may-tinh',TRUE),
 ('00000005-0000-0000-0005-000000000005','00000003-0000-0000-0005-000000000003','Tai nghe không dây','tai-nghe-khong-day',TRUE),
 ('00000005-0000-0000-0005-000000000006','00000003-0000-0000-0005-000000000003','Phụ kiện âm thanh','phu-kien-am-thanh',TRUE),
 ('00000005-0000-0000-0005-000000000007','00000003-0000-0000-0005-000000000008','Giày chạy bộ','giay-chay-bo',TRUE),
 ('00000005-0000-0000-0005-000000000008','00000003-0000-0000-0005-000000000008','Phụ kiện chạy bộ','phu-kien-chay-bo',TRUE),
 ('00000005-0000-0000-0005-000000000009','00000003-0000-0000-0005-000000000001','Phụ kiện lưu trữ ngừng kinh doanh','phu-kien-luu-tru-ngung-kd',FALSE),
 ('00000005-0000-0000-0005-000000000010','00000003-0000-0000-0005-000000000008','Dụng cụ tập luyện ngừng kinh doanh','dung-cu-tap-luyen-ngung-kd',FALSE)
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, slug = EXCLUDED.slug;

-- Dedicated shops for eligibility test cases; never change the existing demo shops.
INSERT INTO shops (
    id, owner_id, name, slug, description, status, is_on_vacation,
    created_at, updated_at
)
SELECT
    ('00000005-0000-0000-0004-' || lpad(n::text, 12, '0'))::uuid,
    ('00000005-0000-0000-0001-' || lpad(n::text, 12, '0'))::uuid,
    (ARRAY['Kho Phụ Kiện Di Động Sài Gòn','Cửa Hàng Công Nghệ Miền Nam','Tiệm Thể Thao Đường Phố','Phụ Kiện Âm Thanh Hà Nội'])[n],
    (ARRAY['kho-phu-kien-di-dong-sai-gon','cua-hang-cong-nghe-mien-nam','tiem-the-thao-duong-pho','phu-kien-am-thanh-ha-noi'])[n],
    (ARRAY[
      'Gian hàng phụ kiện công nghệ hiện đang tạm ngừng hoạt động để kiểm kê.',
      'Cửa hàng thiết bị công nghệ đang trong thời gian bảo trì danh mục.',
      'Gian hàng thể thao hiện đang tạm nghỉ phép định kỳ.',
      'Cửa hàng phụ kiện âm thanh tạm nghỉ lễ và sẽ sớm mở bán trở lại.'
    ])[n],
    CASE WHEN n IN (1,2) THEN 'inactive' ELSE 'active' END,
    n IN (3,4),
    NOW() - INTERVAL '100 days', NOW() - INTERVAL '1 day'
FROM generate_series(1,4) AS g(n)
ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, slug = EXCLUDED.slug, description = EXCLUDED.description, updated_at = NOW();

-- Store a deterministic product/variant plan for use by later statements.
CREATE TEMP TABLE _rec_curated_items (
    product_num INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    product_slug TEXT NOT NULL,
    product_description TEXT NOT NULL,
    unit_price NUMERIC(18,2) NOT NULL,
    attributes JSON NOT NULL
) ON COMMIT DROP;

INSERT INTO _rec_curated_items (product_num, product_name, product_slug, product_description, unit_price, attributes) VALUES
  (1, 'Samsung Galaxy A54 5G 128GB', 'samsung-galaxy-a54-5g-128gb-05-0001', 'Samsung Galaxy A54 5G 128GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Màn hình Super AMOLED 6.4 inch 120Hz, camera 50MP chống rung OIS, kháng nước bụi IP67 và pin 5000mAh. Bộ nhớ 128 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 7490000.00::numeric(18,2), '{"dung_luong": "128 GB", "mau_sac": "Đen", "loai": "điện thoại"}'::json),
  (2, 'Ốp lưng chống sốc trong suốt Spigen cho Galaxy A54 5G', 'op-lung-chong-soc-trong-suot-spigen-cho-galaxy-a54-5g-05-0002', 'Ốp lưng chống sốc trong suốt Spigen cho Galaxy A54 5G được thiết kế chuẩn xác theo kích thước máy Galaxy A54 5G, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Lưng nhựa cứng PC chống ố kết hợp viền TPU dẻo đệm khí 4 góc bảo vệ máy toàn diện khi rơi rớt. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 190000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "Galaxy A54 5G", "mau_sac": "Đen"}'::json),
  (3, 'Laptop ASUS Vivobook 14 X1404 i5-1335U 16GB 512GB', 'laptop-asus-vivobook-14-x1404-i5-1335u-16gb-512gb-05-0003', 'Laptop ASUS Vivobook 14 X1404 i5-1335U 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Màn hình 14 inch FHD chống chói đạt chuẩn bảo vệ mắt TÜV Rheinland, bản lề 180 độ và lớp phủ kháng khuẩn. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 14490000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (4, 'Chuột không dây Logitech M331 Silent Plus chống ồn', 'chuot-khong-day-logitech-m331-silent-plus-chong-on-05-0004', 'Chuột không dây Logitech M331 Silent Plus chống ồn mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Giảm hơn 90% tiếng click chuột phù hợp văn phòng yên tĩnh, đường cong ôm tay phải và pin AA dùng tới 24 tháng. Chuẩn kết nối không dây 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 340000.00::numeric(18,2), '{"ket_noi": "không dây 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (5, 'Tai nghe Bluetooth chụp tai JBL Tune 720BT pin 76 giờ', 'tai-nghe-bluetooth-chup-tai-jbl-tune-720bt-pin-76-gio-05-0005', 'Tai nghe Bluetooth chụp tai JBL Tune 720BT pin 76 giờ đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Âm thanh JBL Pure Bass sống động, thiết kế gập phẳng nhẹ đầu và sạc nhanh 5 phút nghe thêm 3 giờ. Tổng thời lượng pin lên đến 76 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 1590000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "76 giờ", "loai": "tai nghe"}'::json),
  (6, 'Hộp đựng chống sốc vỏ EVA cho tai nghe chụp tai JBL Tune Series', 'hop-dung-chong-soc-vo-eva-cho-tai-nghe-chup-tai-jbl-tune-series-05-0006', 'Hộp đựng chống sốc vỏ EVA cho tai nghe chụp tai JBL Tune Series là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe JBL Tune 720BT/770NC khi sử dụng và di chuyển. Điểm nổi bật: Vỏ cứng bọc vải chống thấm bảo vệ tai nghe khỏi đè bẹp trong balo, ngăn lưới trong đựng cáp sạc gọn gàng. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 165000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "JBL Tune 720BT/770NC", "loai": "phụ kiện âm thanh"}'::json),
  (7, 'Giày chạy bộ nam Nike Air Zoom Pegasus 40 êm ái đa năng', 'giay-chay-bo-nam-nike-air-zoom-pegasus-40-em-ai-da-nang-05-0007', 'Giày chạy bộ nam Nike Air Zoom Pegasus 40 êm ái đa năng được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Hai túi khí Zoom Air kết hợp đệm React bền bỉ, thiết kế đai giữa bàn chân ôm khít phù hợp chạy 5km đến 21km. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 2890000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "40", "loai": "giày chạy bộ"}'::json),
  (8, 'Tất chạy bộ Nike Multiplier cổ trung chống phồng rộp (2 đôi)', 'tat-chay-bo-nike-multiplier-co-trung-chong-phong-rop-2-doi-05-0008', 'Tất chạy bộ Nike Multiplier cổ trung chống phồng rộp (2 đôi) hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Công nghệ Dri-FIT thoát mồ hôi nhanh, dải bo vòm bàn chân chống xô lệch tất khi chạy cự ly dài. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 290000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "39-42", "loai": "phụ kiện chạy bộ"}'::json),
  (9, 'Samsung Galaxy A34 5G 128GB', 'samsung-galaxy-a34-5g-128gb-05-0009', 'Samsung Galaxy A34 5G 128GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Màn hình Super AMOLED 6.6 inch 120Hz sáng 1000 nit, chip Dimensity 1080 mượt mà, kháng nước IP67. Bộ nhớ 128 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 6290000.00::numeric(18,2), '{"dung_luong": "128 GB", "mau_sac": "Xanh Navy", "loai": "điện thoại"}'::json),
  (10, 'Ốp lưng silicone mềm viền camera nhô cho Galaxy A34 5G', 'op-lung-silicone-mem-vien-camera-nho-cho-galaxy-a34-5g-05-0010', 'Ốp lưng silicone mềm viền camera nhô cho Galaxy A34 5G được thiết kế chuẩn xác theo kích thước máy Galaxy A34 5G, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Bề mặt silicone mịn êm tay chống bám mồ hôi vân tay, bên trong lót nhung mềm tránh xước mặt lưng. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 155000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "Galaxy A34 5G", "mau_sac": "Xanh Navy"}'::json),
  (11, 'Laptop Dell Inspiron 14 5430 i5-1340P 16GB 512GB', 'laptop-dell-inspiron-14-5430-i5-1340p-16gb-512gb-05-0011', 'Laptop Dell Inspiron 14 5430 i5-1340P 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Vỏ nhôm sang trọng, màn hình 14 inch FHD+ 16:10 sắc nét và chip dòng P xử lý mượt bảng tính dữ liệu lớn. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 18490000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (12, 'Chuột không dây Logitech M240 Silent kết nối Bluetooth', 'chuot-khong-day-logitech-m240-silent-ket-noi-bluetooth-05-0012', 'Chuột không dây Logitech M240 Silent kết nối Bluetooth mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Không chiếm cổng USB trên laptop mỏng nhẹ, ghép nối nhanh trong vài giây và thao tác cực kỳ êm ái. Chuẩn kết nối Bluetooth ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 360000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (13, 'Tai nghe true wireless Sony WF-C700N bản nâng cấp chống ồn', 'tai-nghe-true-wireless-sony-wf-c700n-ban-nang-cap-chong-on-05-0013', 'Tai nghe true wireless Sony WF-C700N bản nâng cấp chống ồn đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Chống ồn kỹ thuật số kết hợp chế độ Âm thanh Xuyên Âm thông minh, trọng lượng siêu nhẹ đeo êm nhiều giờ. Tổng thời lượng pin lên đến 20 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 2190000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "20 giờ", "loai": "tai nghe"}'::json),
  (14, 'Ốp silicone bảo vệ hộp sạc chống sốc kèm móc khóa cho Sony WF-C700N', 'op-silicone-bao-ve-hop-sac-chong-soc-kem-moc-khoa-cho-sony-wf-c700n-05-0014', 'Ốp silicone bảo vệ hộp sạc chống sốc kèm móc khóa cho Sony WF-C700N là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Sony WF-C700N khi sử dụng và di chuyển. Điểm nổi bật: Silicone dày 2mm chống trầy xước và giảm chấn khi rơi, chừa sẵn lỗ cắm sạc và đèn báo pin chuẩn xác. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 115000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Sony WF-C700N", "loai": "phụ kiện âm thanh"}'::json),
  (15, 'Giày chạy bộ nữ Adidas Supernova Rise đệm Dreamstrike+', 'giay-chay-bo-nu-adidas-supernova-rise-dem-dreamstrike-05-0015', 'Giày chạy bộ nữ Adidas Supernova Rise đệm Dreamstrike+ được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Hệ thống thanh Support Rods hỗ trợ chuyển bước mượt từ gót tới mũi, thân lưới sandwich thoáng khí tốt. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 2990000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "38", "loai": "giày chạy bộ"}'::json),
  (16, 'Tất chạy bộ Adidas Heat.RDY siêu thoáng khí chống nóng bàn chân', 'tat-chay-bo-adidas-heat-rdy-sieu-thoang-khi-chong-nong-ban-chan-05-0016', 'Tất chạy bộ Adidas Heat.RDY siêu thoáng khí chống nóng bàn chân hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Vùng dệt lưới thoáng trên mu bàn chân kết hợp đệm mỏng bảo vệ gót và mũi chân khỏi cọ xát giày. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 240000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "37-40", "loai": "phụ kiện chạy bộ"}'::json),
  (17, 'Samsung Galaxy S23 5G 256GB', 'samsung-galaxy-s23-5g-256gb-05-0017', 'Samsung Galaxy S23 5G 256GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Thiết kế nhỏ gọn 6.1 inch dễ cầm một tay, chip Snapdragon 8 Gen 2 for Galaxy mạnh mẽ và camera Nightography. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 15990000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Bạc", "loai": "điện thoại"}'::json),
  (18, 'Ốp lưng da tổng hợp mỏng gọn cho Galaxy S23 5G', 'op-lung-da-tong-hop-mong-gon-cho-galaxy-s23-5g-05-0018', 'Ốp lưng da tổng hợp mỏng gọn cho Galaxy S23 5G được thiết kế chuẩn xác theo kích thước máy Galaxy S23 5G, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Thiết kế ôm khít thân máy nhỏ gọn, phím bấm kim loại nảy nhạy và tương thích hoàn toàn sạc không dây. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 240000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "Galaxy S23 5G", "mau_sac": "Bạc"}'::json),
  (19, 'Laptop Lenovo IdeaPad Slim 5 14IRL8 i5-13500H 16GB 512GB', 'laptop-lenovo-ideapad-slim-5-14irl8-i5-13500h-16gb-512gb-05-0019', 'Laptop Lenovo IdeaPad Slim 5 14IRL8 i5-13500H 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Chip hiệu năng cao dòng H trong thân máy kim loại mỏng nhẹ 1.46kg, webcam FHD có màn che riêng tư. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 17990000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (20, 'Chuột không dây Dell MS3320W đa chế độ Bluetooth và 2.4GHz', 'chuot-khong-day-dell-ms3320w-da-che-do-bluetooth-va-2-4ghz-05-0020', 'Chuột không dây Dell MS3320W đa chế độ Bluetooth và 2.4GHz mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Chuyển đổi mượt giữa 2 máy tính, cảm biến 1600 DPI chính xác và thời lượng pin lên đến 36 tháng. Chuẩn kết nối Bluetooth & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 520000.00::numeric(18,2), '{"ket_noi": "Bluetooth & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (21, 'Tai nghe chụp tai Anker Soundcore Life Q30 chống ồn đa chế độ', 'tai-nghe-chup-tai-anker-soundcore-life-q30-chong-on-da-che-do-05-0021', 'Tai nghe chụp tai Anker Soundcore Life Q30 chống ồn đa chế độ đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: 3 chế độ ANC riêng cho di chuyển, ngoài trời và trong nhà, màng loa 40mm đạt chuẩn Hi-Res Audio. Tổng thời lượng pin lên đến 40 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 1690000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "40 giờ", "loai": "tai nghe"}'::json),
  (22, 'Túi đựng tai nghe chụp tai cứng lót nhung mềm cỡ lớn đa năng', 'tui-dung-tai-nghe-chup-tai-cung-lot-nhung-mem-co-lon-da-nang-05-0022', 'Túi đựng tai nghe chụp tai cứng lót nhung mềm cỡ lớn đa năng là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Anker Q30 / Sony WH khi sử dụng và di chuyển. Điểm nổi bật: Khung vỏ định hình chắc chắn chống va đập, lớp nhung mịn tránh trầy lớp sơn và dây đai cố định bên trong. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 190000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Anker Q30 / Sony WH", "loai": "phụ kiện âm thanh"}'::json),
  (23, 'Giày chạy bộ nam ASICS GEL-Cumulus 26 nhẹ êm hằng ngày', 'giay-chay-bo-nam-asics-gel-cumulus-26-nhe-em-hang-ngay-05-0023', 'Giày chạy bộ nam ASICS GEL-Cumulus 26 nhẹ êm hằng ngày được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Đệm FF BLAST PLUS kết hợp PureGEL nhẹ nhàng hấp thụ chấn động mặt đường nhựa, lý tưởng chạy phục hồi. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 3190000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "41", "loai": "giày chạy bộ"}'::json),
  (24, 'Tất chạy bộ ASICS Cushion Low-Cut đệm gót và ngón chân êm', 'tat-chay-bo-asics-cushion-low-cut-dem-got-va-ngon-chan-em-05-0024', 'Tất chạy bộ ASICS Cushion Low-Cut đệm gót và ngón chân êm hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Cấu trúc dệt tách riêng chân trái-phải ôm vừa vặn, sợi thoáng khí giảm ẩm và hạn chế mùi hôi. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 220000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "40-43", "loai": "phụ kiện chạy bộ"}'::json),
  (25, 'iPhone 13 128GB chính hãng VN/A', 'iphone-13-128gb-chinh-hang-vn-a-05-0025', 'iPhone 13 128GB chính hãng VN/A là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Màn hình Super Retina XDR OLED 6.1 inch, chip A15 Bionic bền bỉ, cụm camera kép chéo quay phim Cinematic. Bộ nhớ 128 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 13790000.00::numeric(18,2), '{"dung_luong": "128 GB", "mau_sac": "Đen", "loai": "điện thoại"}'::json),
  (26, 'Ốp lưng MagSafe trong suốt viền chống sốc cho iPhone 13', 'op-lung-magsafe-trong-suot-vien-chong-soc-cho-iphone-13-05-0026', 'Ốp lưng MagSafe trong suốt viền chống sốc cho iPhone 13 được thiết kế chuẩn xác theo kích thước máy iPhone 13, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Tích hợp vòng nam châm lực hút chắc chắn cho sạc MagSafe và ví dán, vật liệu chống tia UV lâu ngả màu. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 210000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "iPhone 13", "mau_sac": "Đen"}'::json),
  (27, 'Laptop HP Pavilion 15 eg3093TU i5-1335U 16GB 512GB', 'laptop-hp-pavilion-15-eg3093tu-i5-1335u-16gb-512gb-05-0027', 'Laptop HP Pavilion 15 eg3093TU i5-1335U 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Màn hình rộng 15.6 inch IPS kèm bàn phím số rời tiện nhập liệu, âm thanh B&O trong trẻo. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 16490000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (28, 'Chuột không dây Lenovo ThinkBook Silent Bluetooth gọn nhẹ', 'chuot-khong-day-lenovo-thinkbook-silent-bluetooth-gon-nhe-05-0028', 'Chuột không dây Lenovo ThinkBook Silent Bluetooth gọn nhẹ mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Thiết kế tối giản đồng bộ dòng máy văn phòng, chỉnh nhanh 3 mức DPI 800/1600/2400 và nút bấm yên tĩnh. Chuẩn kết nối Bluetooth 5.0 ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 450000.00::numeric(18,2), '{"ket_noi": "Bluetooth 5.0", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (29, 'Tai nghe true wireless Samsung Galaxy Buds2 nhỏ gọn chống ồn', 'tai-nghe-true-wireless-samsung-galaxy-buds2-nho-gon-chong-on-05-0029', 'Tai nghe true wireless Samsung Galaxy Buds2 nhỏ gọn chống ồn đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Hệ thống loa 2 đường tiếng cân bằng rõ ràng, chống ồn chủ động loại bỏ tới 98% tạp âm nền văn phòng. Tổng thời lượng pin lên đến 20 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 1890000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "20 giờ", "loai": "tai nghe"}'::json),
  (30, 'Vỏ ốp bảo vệ chống sốc có khóa gài cho Samsung Galaxy Buds2', 'vo-op-bao-ve-chong-soc-co-khoa-gai-cho-samsung-galaxy-buds2-05-0030', 'Vỏ ốp bảo vệ chống sốc có khóa gài cho Samsung Galaxy Buds2 là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Galaxy Buds2/Pro/FE khi sử dụng và di chuyển. Điểm nổi bật: Thiết kế khóa bấm chắc chắn không bung nắp khi rơi, hỗ trợ sạc không dây và kèm móc đeo balo. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 145000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Galaxy Buds2/Pro/FE", "loai": "phụ kiện âm thanh"}'::json),
  (31, 'Giày chạy bộ nữ Nike React Infinity Run 4 hỗ trợ chống chấn thương', 'giay-chay-bo-nu-nike-react-infinity-run-4-ho-tro-chong-chan-thuong-05-0031', 'Giày chạy bộ nữ Nike React Infinity Run 4 hỗ trợ chống chấn thương được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Đế rộng ổn định với đệm ReactX êm đàn hồi kết hợp thân Flyknit co giãn thoáng khí và chống thấm nhẹ mũi giày. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 3390000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "38", "loai": "giày chạy bộ"}'::json),
  (32, 'Bó bắp chân chạy bộ co giãn nén cơ giúp giảm mỏi cơ khi chạy dài', 'bo-bap-chan-chay-bo-co-gian-nen-co-giup-giam-moi-co-khi-chay-dai-05-0032', 'Bó bắp chân chạy bộ co giãn nén cơ giúp giảm mỏi cơ khi chạy dài hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Tạo áp lực nén đều hỗ trợ tuần hoàn máu và giảm rung lắc cơ bắp chân trên các cung đường trên 10km. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 260000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "M-L", "loai": "phụ kiện chạy bộ"}'::json),
  (33, 'iPhone 14 Pro 128GB chính hãng VN/A', 'iphone-14-pro-128gb-chinh-hang-vn-a-05-0033', 'iPhone 14 Pro 128GB chính hãng VN/A là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Dynamic Island trực quan, màn hình ProMotion 120Hz Always-On, camera chính 48MP và khung thép không gỉ. Bộ nhớ 128 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 21990000.00::numeric(18,2), '{"dung_luong": "128 GB", "mau_sac": "Xanh Navy", "loai": "điện thoại"}'::json),
  (34, 'Ốp lưng nhám mờ viền màu chống vân tay cho iPhone 14 Pro', 'op-lung-nham-mo-vien-mau-chong-van-tay-cho-iphone-14-pro-05-0034', 'Ốp lưng nhám mờ viền màu chống vân tay cho iPhone 14 Pro được thiết kế chuẩn xác theo kích thước máy iPhone 14 Pro, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Mặt lưng mờ mịn khoe nhẹ logo, gờ bảo vệ cụm camera dày 1.5mm không chạm mặt bàn khi đặt ngửa. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 220000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "iPhone 14 Pro", "mau_sac": "Xanh Navy"}'::json),
  (35, 'Laptop Acer Aspire 5 Spin 14 cảm ứng i5-1335U 16GB 512GB', 'laptop-acer-aspire-5-spin-14-cam-ung-i5-1335u-16gb-512gb-05-0035', 'Laptop Acer Aspire 5 Spin 14 cảm ứng i5-1335U 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Bản lề gập xoay 360 độ linh hoạt kèm bút cảm ứng lưu gọn trong thân máy, lý tưởng ghi chú thuyết trình. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 16990000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (36, 'Chuột không dây ASUS Marshmallow MD100 thay nắp từ tính', 'chuot-khong-day-asus-marshmallow-md100-thay-nap-tu-tinh-05-0036', 'Chuột không dây ASUS Marshmallow MD100 thay nắp từ tính mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Trọng lượng chỉ 56g kèm dây xách gọn và 2 mặt nắp thay đổi màu sắc, bề mặt phủ kháng khuẩn an toàn. Chuẩn kết nối Bluetooth & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 590000.00::numeric(18,2), '{"ket_noi": "Bluetooth & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (37, 'Tai nghe chụp tai Marshall Major IV bản đen cổ điển', 'tai-nghe-chup-tai-marshall-major-iv-ban-den-co-dien-05-0037', 'Tai nghe chụp tai Marshall Major IV bản đen cổ điển đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Âm bass giàu năng lượng, thời lượng pin dẫn đầu phân khúc 80 giờ cùng khả năng sạc không dây tiện lợi. Tổng thời lượng pin lên đến 80 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 3190000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "80 giờ", "loai": "tai nghe"}'::json),
  (38, 'Hộp đựng da tổng hợp lót nỉ phong cách cổ điển cho Marshall Major IV', 'hop-dung-da-tong-hop-lot-ni-phong-cach-co-dien-cho-marshall-major-iv-05-0038', 'Hộp đựng da tổng hợp lót nỉ phong cách cổ điển cho Marshall Major IV là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Marshall Major IV khi sử dụng và di chuyển. Điểm nổi bật: Vừa khít phom gập gọn của dòng Major, mặt ngoài vân da sang trọng đồng bộ phong cách tai nghe. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 220000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Marshall Major IV", "loai": "phụ kiện âm thanh"}'::json),
  (39, 'Giày chạy bộ Adidas Duramo Speed luyện tốc độ nhẹ chân', 'giay-chay-bo-adidas-duramo-speed-luyen-toc-do-nhe-chan-05-0039', 'Giày chạy bộ Adidas Duramo Speed luyện tốc độ nhẹ chân được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Đệm Lightstrike phản hồi nhanh trong mức giá dễ tiếp cận, đế Adiwear bám đường tốt cho bài tập biến tốc. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 1890000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "41", "loai": "giày chạy bộ"}'::json),
  (40, 'Tất chạy bộ cổ thấp chống trượt gót Coolmate Active Running (3 đôi)', 'tat-chay-bo-co-thap-chong-truot-got-coolmate-active-running-3-doi-05-0040', 'Tất chạy bộ cổ thấp chống trượt gót Coolmate Active Running (3 đôi) hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Gờ đệm cao sau gót ngăn cổ giày cọ rách da chân, chất sợi mềm nhẹ mau khô sau khi giặt. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 175000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "39-42", "loai": "phụ kiện chạy bộ"}'::json),
  (41, 'iPhone 15 256GB chính hãng VN/A', 'iphone-15-256gb-chinh-hang-vn-a-05-0041', 'iPhone 15 256GB chính hãng VN/A là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Cổng USB-C tiện dụng, mặt lưng kính pha màu nhám mịn, camera 48MP chụp chân dung thế hệ mới. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 21490000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Bạc", "loai": "điện thoại"}'::json),
  (42, 'Ốp lưng silicone MagSafe lót nỉ cao cấp cho iPhone 15', 'op-lung-silicone-magsafe-lot-ni-cao-cap-cho-iphone-15-05-0042', 'Ốp lưng silicone MagSafe lót nỉ cao cấp cho iPhone 15 được thiết kế chuẩn xác theo kích thước máy iPhone 15, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Chất silicone lỏng chống bám mực dễ lau sạch, lực hút từ tính mạnh giữ chắc đế sạc trên ô tô. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 250000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "iPhone 15", "mau_sac": "Bạc"}'::json),
  (43, 'Laptop MSI Modern 14 C13M i5-1335U 16GB 512GB', 'laptop-msi-modern-14-c13m-i5-1335u-16gb-512gb-05-0043', 'Laptop MSI Modern 14 C13M i5-1335U 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Trọng lượng nhẹ chỉ 1.4kg thuận tiện di chuyển hằng ngày, bàn phím có đèn nền trắng và đầy đủ cổng kết nối. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 13990000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (44, 'Chuột không dây Logitech M190 Full-Size ôm trọn lòng bàn tay', 'chuot-khong-day-logitech-m190-full-size-om-tron-long-ban-tay-05-0044', 'Chuột không dây Logitech M190 Full-Size ôm trọn lòng bàn tay mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Kích thước tiêu chuẩn thoải mái cho người tay trung bình đến lớn, con lăn cuộn từng dòng chuẩn xác. Chuẩn kết nối không dây 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 290000.00::numeric(18,2), '{"ket_noi": "không dây 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (45, 'Tai nghe true wireless Xiaomi Buds 4 Pro chống ồn thông minh', 'tai-nghe-true-wireless-xiaomi-buds-4-pro-chong-on-thong-minh-05-0045', 'Tai nghe true wireless Xiaomi Buds 4 Pro chống ồn thông minh đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Hỗ trợ âm thanh không gian và codec LDAC chất lượng cao, 3 micro kết hợp cảm biến xương lọc ồn đàm thoại. Tổng thời lượng pin lên đến 38 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 2490000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "38 giờ", "loai": "tai nghe"}'::json),
  (46, 'Bộ 3 cặp nút tai nghe bọt biển Memory Foam cách âm cỡ S/M/L', 'bo-3-cap-nut-tai-nghe-bot-bien-memory-foam-cach-am-co-s-m-l-05-0046', 'Bộ 3 cặp nút tai nghe bọt biển Memory Foam cách âm cỡ S/M/L là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Tai nghe True Wireless khi sử dụng và di chuyển. Điểm nổi bật: Mút hoạt tính giãn nở ôm khít ống tai tăng cường độ bám và hiệu quả chống ồn thụ động rõ rệt. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 135000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Tai nghe True Wireless", "loai": "phụ kiện âm thanh"}'::json),
  (47, 'Giày chạy bộ nam ASICS GEL-Excite 10 cho người mới tập chạy', 'giay-chay-bo-nam-asics-gel-excite-10-cho-nguoi-moi-tap-chay-05-0047', 'Giày chạy bộ nam ASICS GEL-Excite 10 cho người mới tập chạy được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Đệm AMPLIFOAM PLUS dày hơn cùng công nghệ GEL ở gót chân mang lại cảm giác êm mềm ngay từ bước đầu tiên. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 1790000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "42", "loai": "giày chạy bộ"}'::json),
  (48, 'Dây giày chạy bộ co giãn khóa rút nhanh không cần buộc nơ', 'day-giay-chay-bo-co-gian-khoa-rut-nhanh-khong-can-buoc-no-05-0048', 'Dây giày chạy bộ co giãn khóa rút nhanh không cần buộc nơ hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Biến đôi giày buộc dây thành xỏ nhanh tiện lợi, độ đàn hồi ôm chân đều và không bao giờ bị tuột dây khi chạy. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 95000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "Free size", "loai": "phụ kiện chạy bộ"}'::json),
  (49, 'Xiaomi Redmi Note 12 Pro 5G 256GB', 'xiaomi-redmi-note-12-pro-5g-256gb-05-0049', 'Xiaomi Redmi Note 12 Pro 5G 256GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Cảm biến ảnh Sony IMX766 có chống rung quang học OIS, màn hình Flow AMOLED 120Hz và sạc nhanh 67W. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 6990000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Đen", "loai": "điện thoại"}'::json),
  (50, 'Ốp lưng lưng kính cường lực viền dẻo cho Redmi Note 12 Pro 5G', 'op-lung-lung-kinh-cuong-luc-vien-deo-cho-redmi-note-12-pro-5g-05-0050', 'Ốp lưng lưng kính cường lực viền dẻo cho Redmi Note 12 Pro 5G được thiết kế chuẩn xác theo kích thước máy Redmi Note 12 Pro, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Mặt lưng kính sáng bóng sang trọng chống trầy xước, viền TPU mềm giúp tháo lắp nhanh không trầy cạnh. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 165000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "Redmi Note 12 Pro", "mau_sac": "Đen"}'::json),
  (51, 'Laptop MacBook Air 13 inch M2 8GB 256GB chính hãng VN/A', 'laptop-macbook-air-13-inch-m2-8gb-256gb-chinh-hang-vn-a-05-0051', 'Laptop MacBook Air 13 inch M2 8GB 256GB chính hãng VN/A là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Thiết kế siêu mỏng 11.3mm, màn hình Liquid Retina 13.6 inch sáng 500 nit, pin dùng trọn 18 giờ không cần mang sạc. Cấu hình RAM 8 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 22490000.00::numeric(18,2), '{"ram": "8 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (52, 'Chuột không dây Xiaomi Mi Dual Mode Wireless Mouse Silent', 'chuot-khong-day-xiaomi-mi-dual-mode-wireless-mouse-silent-05-0052', 'Chuột không dây Xiaomi Mi Dual Mode Wireless Mouse Silent mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Kết nối 2 máy tính chuyển nhanh bằng nút nhấn đỉnh chuột, bổ sung 2 nút tiến/lùi bên hông duyệt web tiện lợi. Chuẩn kết nối Bluetooth & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 350000.00::numeric(18,2), '{"ket_noi": "Bluetooth & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (53, 'Tai nghe chụp tai Sony WH-CH720N chống ồn chip V1 siêu nhẹ', 'tai-nghe-chup-tai-sony-wh-ch720n-chong-on-chip-v1-sieu-nhe-05-0053', 'Tai nghe chụp tai Sony WH-CH720N chống ồn chip V1 siêu nhẹ đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Trọng lượng chỉ 192g nhẹ nhất trong dòng tai nghe chống ồn chụp tai Sony, kết nối đa điểm 2 thiết bị. Tổng thời lượng pin lên đến 35 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 2490000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "35 giờ", "loai": "tai nghe"}'::json),
  (54, 'Cáp âm thanh 3.5mm 2 đầu mạ vàng dài 1.5m cho tai nghe chụp tai Sony', 'cap-am-thanh-3-5mm-2-dau-ma-vang-dai-1-5m-cho-tai-nghe-chup-tai-sony-05-0054', 'Cáp âm thanh 3.5mm 2 đầu mạ vàng dài 1.5m cho tai nghe chụp tai Sony là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Sony WH-CH720N/XM khi sử dụng và di chuyển. Điểm nổi bật: Chuyển nhanh sang nghe có dây không độ trễ trên máy tính hoặc máy bay khi hết pin, dây bọc dù bền. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 120000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Sony WH-CH720N/XM", "loai": "phụ kiện âm thanh"}'::json),
  (55, 'Giày chạy bộ nữ Nike Quest 5 nhẹ thoáng cho đường bằng', 'giay-chay-bo-nu-nike-quest-5-nhe-thoang-cho-duong-bang-05-0055', 'Giày chạy bộ nữ Nike Quest 5 nhẹ thoáng cho đường bằng được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Thiết kế tối giản gọn chân, lớp đệm bọt cao hơn tăng độ êm gót và dây buộc cố định giữa bàn chân chắc chắn. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 1750000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "38", "loai": "giày chạy bộ"}'::json),
  (56, 'Lót giày chạy bộ EVA đệm gót hấp thụ chấn động giảm đau gan bàn chân', 'lot-giay-chay-bo-eva-dem-got-hap-thu-chan-dong-giam-dau-gan-ban-chan-05-0056', 'Lót giày chạy bộ EVA đệm gót hấp thụ chấn động giảm đau gan bàn chân hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Nâng đỡ vòm bàn chân êm ái, đục lỗ thoáng khí toàn bề mặt và dễ cắt theo vạch size in sẵn dưới đế. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 165000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "38-42", "loai": "phụ kiện chạy bộ"}'::json),
  (57, 'Xiaomi 13 Lite 5G 256GB', 'xiaomi-13-lite-5g-256gb-05-0057', 'Xiaomi 13 Lite 5G 256GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Thân máy cong siêu mỏng nhẹ chỉ 171g, camera selfie kép 32MP góc rộng kèm đèn trợ sáng tự nhiên. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 8490000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Xanh Navy", "loai": "điện thoại"}'::json),
  (58, 'Ốp lưng siêu mỏng nhám mịn chống bám mồ hôi cho Xiaomi 13 Lite', 'op-lung-sieu-mong-nham-min-chong-bam-mo-hoi-cho-xiaomi-13-lite-05-0058', 'Ốp lưng siêu mỏng nhám mịn chống bám mồ hôi cho Xiaomi 13 Lite được thiết kế chuẩn xác theo kích thước máy Xiaomi 13 Lite, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Độ mỏng chỉ 1.0mm giữ trọn thiết kế thanh thoát siêu nhẹ của máy, khoét chính xác từng loa và cổng sạc. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 145000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "Xiaomi 13 Lite", "mau_sac": "Xanh Navy"}'::json),
  (59, 'Laptop Lenovo ThinkBook 14 G6 IRL i5-13420H 16GB 512GB', 'laptop-lenovo-thinkbook-14-g6-irl-i5-13420h-16gb-512gb-05-0059', 'Laptop Lenovo ThinkBook 14 G6 IRL i5-13420H 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Phong cách doanh nhân hai tông màu xám lịch lãm, vỏ nhôm chắc chắn, tích hợp cổng mạng LAN RJ45 và Thunderbolt 4. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 17490000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (60, 'Chuột không dây Ugreen MU006 công thái học 4000 DPI êm ái', 'chuot-khong-day-ugreen-mu006-cong-thai-hoc-4000-dpi-em-ai-05-0060', 'Chuột không dây Ugreen MU006 công thái học 4000 DPI êm ái mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Thiết kế nâng đỡ ngón cái chống mỏi cổ tay khi làm việc dài giờ, 5 mức DPI linh hoạt cho màn hình 4K. Chuẩn kết nối Bluetooth & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 320000.00::numeric(18,2), '{"ket_noi": "Bluetooth & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (61, 'Tai nghe true wireless JBL Tune Beam chống ồn pin 48 giờ', 'tai-nghe-true-wireless-jbl-tune-beam-chong-on-pin-48-gio-05-0061', 'Tai nghe true wireless JBL Tune Beam chống ồn pin 48 giờ đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Dạng thân đóng kín cách âm tự nhiên tốt, chuẩn kháng bụi nước IP54 và 4 micro đàm thoại rõ ràng. Tổng thời lượng pin lên đến 48 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 1790000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "48 giờ", "loai": "tai nghe"}'::json),
  (62, 'Bút vệ sinh tai nghe true wireless 3 trong 1 đầu kim loại và bông mềm', 'but-ve-sinh-tai-nghe-true-wireless-3-trong-1-dau-kim-loai-va-bong-mem-05-0062', 'Bút vệ sinh tai nghe true wireless 3 trong 1 đầu kim loại và bông mềm là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Tai nghe True Wireless khi sử dụng và di chuyển. Điểm nổi bật: Làm sạch nhẹ nhàng ráy tai ở màng loa, kẽ hộp sạc và chân tiếp xúc pin giúp âm thanh luôn trong rõ. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 85000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Tai nghe True Wireless", "loai": "phụ kiện âm thanh"}'::json),
  (63, 'Giày chạy bộ đường dài Adidas Boston 12 thanh năng lượng EnergyRods', 'giay-chay-bo-duong-dai-adidas-boston-12-thanh-nang-luong-energyrods-05-0063', 'Giày chạy bộ đường dài Adidas Boston 12 thanh năng lượng EnergyRods được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Thanh sợi thủy tinh EnergyRods 2.0 tối ưu lực đẩy về phía trước kết hợp đế cao su Continental bám đường cực đỉnh. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 3790000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "41", "loai": "giày chạy bộ"}'::json),
  (64, 'Đai đeo số BIB chạy bộ marathon tích hợp 6 khe cài gel năng lượng', 'dai-deo-so-bib-chay-bo-marathon-tich-hop-6-khe-cai-gel-nang-luong-05-0064', 'Đai đeo số BIB chạy bộ marathon tích hợp 6 khe cài gel năng lượng hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Gắn số báo danh giải chạy mà không cần ghim băng làm rách áo thể thao, kèm chỗ cài gel tiện lấy khi chạy. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 145000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "Free size", "loai": "phụ kiện chạy bộ"}'::json),
  (65, 'Xiaomi POCO X5 Pro 5G 256GB', 'xiaomi-poco-x5-pro-5g-256gb-05-0065', 'Xiaomi POCO X5 Pro 5G 256GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Chip Snapdragon 778G ổn định, màn hình AMOLED 120Hz Dolby Vision, camera 108MP và sạc turbo 67W. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 6790000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Bạc", "loai": "điện thoại"}'::json),
  (66, 'Ốp lưng chống sốc vân carbon tản nhiệt cho POCO X5 Pro 5G', 'op-lung-chong-soc-van-carbon-tan-nhiet-cho-poco-x5-pro-5g-05-0066', 'Ốp lưng chống sốc vân carbon tản nhiệt cho POCO X5 Pro 5G được thiết kế chuẩn xác theo kích thước máy POCO X5 Pro, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Rãnh thoát nhiệt mặt trong hỗ trợ tản nóng khi chơi game, vân carbon bám tay chống trượt hiệu quả. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 175000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "POCO X5 Pro", "mau_sac": "Bạc"}'::json),
  (67, 'Laptop ASUS Zenbook 14 OLED UX3402 i5-1340P 16GB 512GB', 'laptop-asus-zenbook-14-oled-ux3402-i5-1340p-16gb-512gb-05-0067', 'Laptop ASUS Zenbook 14 OLED UX3402 i5-1340P 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Màn hình OLED 2.8K 90Hz siêu mịn chuẩn màu đồ họa, trọng lượng 1.39kg và Touchpad tích hợp NumberPad 2.0. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 21990000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (68, 'Chuột không dây Baseus F01B Tri-Mode kết nối 3 thiết bị', 'chuot-khong-day-baseus-f01b-tri-mode-ket-noi-3-thiet-bi-05-0068', 'Chuột không dây Baseus F01B Tri-Mode kết nối 3 thiết bị mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Phím bấm Silent nhẹ êm, chuyển đổi liền mạch giữa laptop, máy tính bảng và PC chỉ với 1 nút bấm đáy chuột. Chuẩn kết nối Bluetooth 5.0 & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 280000.00::numeric(18,2), '{"ket_noi": "Bluetooth 5.0 & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (69, 'Tai nghe chụp tai Baseus Bowie H1i chống ồn 38dB Hi-Res', 'tai-nghe-chup-tai-baseus-bowie-h1i-chong-on-38db-hi-res-05-0069', 'Tai nghe chụp tai Baseus Bowie H1i chống ồn 38dB Hi-Res đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Chứng nhận âm thanh Hi-Res, đệm tai mềm thoáng và độ trễ thấp 0.038s khi xem phim hoặc chơi game. Tổng thời lượng pin lên đến 70 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 990000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "70 giờ", "loai": "tai nghe"}'::json),
  (70, 'Bọc chụp tai nghe vải thoáng khí thấm mồ hôi chống bong da', 'boc-chup-tai-nghe-vai-thoang-khi-tham-mo-hoi-chong-bong-da-05-0070', 'Bọc chụp tai nghe vải thoáng khí thấm mồ hôi chống bong da là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Tai nghe Over-Ear khi sử dụng và di chuyển. Điểm nổi bật: Chất vải thun lạnh co giãn dễ tháo giặt, giúp đeo tai nghe chụp tai trong phòng không điều hòa đỡ hầm nóng. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 95000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Tai nghe Over-Ear", "loai": "phụ kiện âm thanh"}'::json),
  (71, 'Giày chạy bộ ASICS Magic Speed 3 tấm carbon bứt tốc thi đấu', 'giay-chay-bo-asics-magic-speed-3-tam-carbon-but-toc-thi-dau-05-0071', 'Giày chạy bộ ASICS Magic Speed 3 tấm carbon bứt tốc thi đấu được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Tấm carbon toàn chiều dài phối hợp 2 lớp đệm FF BLAST PLUS cho bước sải nhanh và ổn định ở cự ly 10km–42km. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 3990000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "42", "loai": "giày chạy bộ"}'::json),
  (72, 'Mũ nửa đầu chạy bộ Nike Dri-FIT Visor siêu nhẹ thoáng đỉnh đầu', 'mu-nua-dau-chay-bo-nike-dri-fit-visor-sieu-nhe-thoang-dinh-dau-05-0072', 'Mũ nửa đầu chạy bộ Nike Dri-FIT Visor siêu nhẹ thoáng đỉnh đầu hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Vành mũ cong chắn nắng chói mắt trong khi đỉnh đầu mở giúp tản nhiệt tối đa dưới trời nắng nóng. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 450000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "Free size", "loai": "phụ kiện chạy bộ"}'::json),
  (73, 'OPPO Reno10 5G 256GB', 'oppo-reno10-5g-256gb-05-0073', 'OPPO Reno10 5G 256GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Ống kính chân dung tele 32MP zoom quang 2x xóa phông tự nhiên, màn hình cong 3D 120Hz và sạc 67W. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 8990000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Đen", "loai": "điện thoại"}'::json),
  (74, 'Ốp lưng TPU trong suốt ôm màn hình cong cho OPPO Reno10 5G', 'op-lung-tpu-trong-suot-om-man-hinh-cong-cho-oppo-reno10-5g-05-0074', 'Ốp lưng TPU trong suốt ôm màn hình cong cho OPPO Reno10 5G được thiết kế chuẩn xác theo kích thước máy OPPO Reno10 5G, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Thiết kế bo sát viền cong 3D không gây bong miếng dán màn hình, 4 góc đệm giảm chấn khi va chạm. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 150000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "OPPO Reno10 5G", "mau_sac": "Đen"}'::json),
  (75, 'Laptop Dell Vostro 3430 i5-1335U 8GB 512GB', 'laptop-dell-vostro-3430-i5-1335u-8gb-512gb-05-0075', 'Laptop Dell Vostro 3430 i5-1335U 8GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Ổn định bền bỉ cho kế toán và nhân sự văn phòng, dễ nâng cấp thêm thanh RAM thứ hai và đầy đủ cổng HDMI/LAN. Cấu hình RAM 8 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 14990000.00::numeric(18,2), '{"ram": "8 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (76, 'Chuột không dây Logitech M720 Triathlon đa thiết bị 8 nút', 'chuot-khong-day-logitech-m720-triathlon-da-thiet-bi-8-nut-05-0076', 'Chuột không dây Logitech M720 Triathlon đa thiết bị 8 nút mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Con lăn siêu tốc cuộn tài liệu trăm trang trong nháy mắt, hỗ trợ Logitech Flow kéo thả file giữa 3 máy. Chuẩn kết nối Bluetooth & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 990000.00::numeric(18,2), '{"ket_noi": "Bluetooth & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (77, 'Tai nghe true wireless Anker Soundcore R50i NC có giá đỡ điện thoại', 'tai-nghe-true-wireless-anker-soundcore-r50i-nc-co-gia-do-dien-thoai-05-0077', 'Tai nghe true wireless Anker Soundcore R50i NC có giá đỡ điện thoại đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Hộp sạc tích hợp rãnh dựng điện thoại độc đáo, chống ồn 42dB và kháng nước bụi IP54 bền bỉ. Tổng thời lượng pin lên đến 45 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 690000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "45 giờ", "loai": "tai nghe"}'::json),
  (78, 'Túi vải nhung rút dây đựng tai nghe và cáp sạc chống trầy nhỏ gọn', 'tui-vai-nhung-rut-day-dung-tai-nghe-va-cap-sac-chong-tray-nho-gon-05-0078', 'Túi vải nhung rút dây đựng tai nghe và cáp sạc chống trầy nhỏ gọn là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Tai nghe & Phụ kiện khi sử dụng và di chuyển. Điểm nổi bật: Chất vải dày mềm bảo vệ hộp sạc khỏi chìa khóa trong túi xách, nhẹ gọn không chiếm diện tích. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 75000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Tai nghe & Phụ kiện", "loai": "phụ kiện âm thanh"}'::json),
  (79, 'Giày chạy bộ nữ Nike Vomero 17 đệm kép ZoomX siêu êm', 'giay-chay-bo-nu-nike-vomero-17-dem-kep-zoomx-sieu-em-05-0079', 'Giày chạy bộ nữ Nike Vomero 17 đệm kép ZoomX siêu êm được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Hai tầng bọt ZoomX và Cushlon 3.0 mang lại độ êm tối đa bảo vệ đầu gối cho những buổi chạy dài cuối tuần. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 3690000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "39", "loai": "giày chạy bộ"}'::json),
  (80, 'Túi đựng giày chạy bộ chống thấm 2 ngăn thoáng khí có khóa kéo', 'tui-dung-giay-chay-bo-chong-tham-2-ngan-thoang-khi-co-khoa-keo-05-0080', 'Túi đựng giày chạy bộ chống thấm 2 ngăn thoáng khí có khóa kéo hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Đựng vừa giày chạy tới size 45 kèm ngăn lưới ngoài đựng tất sạch, giữ balo không bám mùi hay đất cát. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 185000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "Cỡ 35x22cm", "loai": "phụ kiện chạy bộ"}'::json),
  (81, 'OPPO A78 256GB chính hãng', 'oppo-a78-256gb-chinh-hang-05-0081', 'OPPO A78 256GB chính hãng là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Màn hình AMOLED 90Hz tích hợp vân tay dưới màn hình, loa kép nổi và sạc nhanh SuperVOOC 67W. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 5790000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Xanh Navy", "loai": "điện thoại"}'::json),
  (82, 'Ốp lưng chống sốc có chân đế gập xem phim cho OPPO A78', 'op-lung-chong-soc-co-chan-de-gap-xem-phim-cho-oppo-a78-05-0082', 'Ốp lưng chống sốc có chân đế gập xem phim cho OPPO A78 được thiết kế chuẩn xác theo kích thước máy OPPO A78, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Tích hợp chân chống hợp kim ẩn gọn sau lưng dựng ngang dọc tiện lợi khi học online hoặc xem video. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 180000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "OPPO A78", "mau_sac": "Xanh Navy"}'::json),
  (83, 'Laptop HP 14 ep0112TU i5-1335U 16GB 512GB', 'laptop-hp-14-ep0112tu-i5-1335u-16gb-512gb-05-0083', 'Laptop HP 14 ep0112TU i5-1335U 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Thiết kế mỏng nhẹ thanh lịch, sạc nhanh HP Fast Charge nạp 50% pin chỉ trong 45 phút giữa các ca họp. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 15290000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (84, 'Chuột không dây công thái học Ugreen Vertical giảm mỏi cổ tay', 'chuot-khong-day-cong-thai-hoc-ugreen-vertical-giam-moi-co-tay-05-0084', 'Chuột không dây công thái học Ugreen Vertical giảm mỏi cổ tay mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Góc cầm đứng 57 độ giữ xương cẳng tay thẳng tự nhiên, nút bấm êm và 4 mức DPI đến 4000. Chuẩn kết nối Bluetooth & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 440000.00::numeric(18,2), '{"ket_noi": "Bluetooth & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (85, 'Tai nghe chụp tai Edifier W820NB Plus chống ồn LDAC', 'tai-nghe-chup-tai-edifier-w820nb-plus-chong-on-ldac-05-0085', 'Tai nghe chụp tai Edifier W820NB Plus chống ồn LDAC đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Driver 40mm phủ titan hỗ trợ codec LDAC không dây lẫn cắm cáp USB-C giải mã âm thanh trực tiếp. Tổng thời lượng pin lên đến 49 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 1490000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "49 giờ", "loai": "tai nghe"}'::json),
  (86, 'Đế treo tai nghe chụp tai kẹp cạnh bàn hợp kim nhôm xoay 360 độ', 'de-treo-tai-nghe-chup-tai-kep-canh-ban-hop-kim-nhom-xoay-360-do-05-0086', 'Đế treo tai nghe chụp tai kẹp cạnh bàn hợp kim nhôm xoay 360 độ là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Tai nghe chụp tai khi sử dụng và di chuyển. Điểm nổi bật: Kẹp gọn dưới mép bàn giải phóng không gian làm việc, có rãnh kẹp giữ dây cáp sạc tai nghe ngăn nắp. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 195000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Tai nghe chụp tai", "loai": "phụ kiện âm thanh"}'::json),
  (87, 'Giày chạy bộ nam Adidas Runfalcon 5 đa năng đi bộ và chạy nhẹ', 'giay-chay-bo-nam-adidas-runfalcon-5-da-nang-di-bo-va-chay-nhe-05-0087', 'Giày chạy bộ nam Adidas Runfalcon 5 đa năng đi bộ và chạy nhẹ được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Đệm Cloudfoam êm ái nhẹ nhàng, thân vải lưới thoáng mát phù hợp cả chạy công viên lẫn đi học đi làm. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 1490000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "41", "loai": "giày chạy bộ"}'::json),
  (88, 'Bình nước mềm chạy bộ TPU 500ml không BPA gấp gọn bỏ túi đai', 'binh-nuoc-mem-chay-bo-tpu-500ml-khong-bpa-gap-gon-bo-tui-dai-05-0088', 'Bình nước mềm chạy bộ TPU 500ml không BPA gấp gọn bỏ túi đai hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Van cắn silicone chống rò rỉ nước, bình tự thu gọn khi uống cạn giúp không phát tiếng óc ách lúc chạy. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 195000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "500ml", "loai": "phụ kiện chạy bộ"}'::json),
  (89, 'Samsung Galaxy M54 5G 256GB', 'samsung-galaxy-m54-5g-256gb-05-0089', 'Samsung Galaxy M54 5G 256GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Pin khủng 6000mAh dùng suốt 2 ngày, camera chính 108MP OIS và màn hình Super AMOLED Plus 6.7 inch 120Hz. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 8290000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Bạc", "loai": "điện thoại"}'::json),
  (90, 'Ốp lưng dẻo chống sốc viền dày bảo vệ camera cho Galaxy M54', 'op-lung-deo-chong-soc-vien-day-bao-ve-camera-cho-galaxy-m54-05-0090', 'Ốp lưng dẻo chống sốc viền dày bảo vệ camera cho Galaxy M54 được thiết kế chuẩn xác theo kích thước máy Galaxy M54 5G, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Che chắn trọn vẹn cụm camera 108MP với viền gờ cao, chất liệu TPU bền bỉ cầm nắm chắc chắn. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 165000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "Galaxy M54 5G", "mau_sac": "Bạc"}'::json),
  (91, 'Laptop Acer Swift Go 14 OLED Core Ultra 5 16GB 512GB', 'laptop-acer-swift-go-14-oled-core-ultra-5-16gb-512gb-05-0091', 'Laptop Acer Swift Go 14 OLED Core Ultra 5 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Màn hình OLED 2.8K 90Hz sống động, chip Intel Core Ultra tích hợp nhân AI và hai cổng Thunderbolt 4 tốc độ cao. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 21490000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (92, 'Chuột không dây HP Z3700 siêu mỏng thời trang', 'chuot-khong-day-hp-z3700-sieu-mong-thoi-trang-05-0092', 'Chuột không dây HP Z3700 siêu mỏng thời trang mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Thân chuột mỏng nhẹ bỏ gọn túi chống sốc laptop, cảm biến LED xanh hoạt động tốt trên nhiều mặt bàn. Chuẩn kết nối không dây 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 370000.00::numeric(18,2), '{"ket_noi": "không dây 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (93, 'Tai nghe true wireless Ugreen HiTune S3 dạng kẹp tai open-ear', 'tai-nghe-true-wireless-ugreen-hitune-s3-dang-kep-tai-open-ear-05-0093', 'Tai nghe true wireless Ugreen HiTune S3 dạng kẹp tai open-ear đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Thiết kế kẹp vành tai siêu nhẹ 5.3g không nhét sâu vào ống tai, nghe nhạc thoải mái vẫn nhận biết xung quanh. Tổng thời lượng pin lên đến 30 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 590000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "30 giờ", "loai": "tai nghe"}'::json),
  (94, 'Bộ chuyển đổi USB-C sang 3.5mm Hi-Res nghe nhạc không dây bị trễ', 'bo-chuyen-doi-usb-c-sang-3-5mm-hi-res-nghe-nhac-khong-day-bi-tre-05-0094', 'Bộ chuyển đổi USB-C sang 3.5mm Hi-Res nghe nhạc không dây bị trễ là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Tai nghe & Loa 3.5mm khi sử dụng và di chuyển. Điểm nổi bật: Chip DAC rời cho âm trường sạch sẽ, hỗ trợ nút điều khiển trên dây và tương thích điện thoại/laptop USB-C. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 190000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Tai nghe & Loa 3.5mm", "loai": "phụ kiện âm thanh"}'::json),
  (95, 'Giày chạy bộ địa hình ASICS GEL-Trabuco 12 đế gai bám dốc', 'giay-chay-bo-dia-hinh-asics-gel-trabuco-12-de-gai-bam-doc-05-0095', 'Giày chạy bộ địa hình ASICS GEL-Trabuco 12 đế gai bám dốc được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Đế ASICSGRIP bám chắc trên đất ướt đá trơn, tấm bảo vệ chống đá đâm dưới lòng bàn chân an toàn khi leo trail. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 3490000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "42", "loai": "giày chạy bộ"}'::json),
  (96, 'Găng tay chạy bộ mỏng nhẹ cảm ứng giữ ấm buổi sáng sớm', 'gang-tay-chay-bo-mong-nhe-cam-ung-giu-am-buoi-sang-som-05-0096', 'Găng tay chạy bộ mỏng nhẹ cảm ứng giữ ấm buổi sáng sớm hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Vải co giãn thoáng ẩm tránh cóng tay khi chạy mùa đông hoặc chạy trail vùng cao Đà Lạt, Sa Pa. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 220000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "M-L", "loai": "phụ kiện chạy bộ"}'::json),
  (97, 'Xiaomi Redmi Note 13 256GB', 'xiaomi-redmi-note-13-256gb-05-0097', 'Xiaomi Redmi Note 13 256GB là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Viền màn hình siêu mỏng AMOLED 120Hz, camera 108MP sắc nét, cảm biến vân tay trong màn hình và sạc 33W. Bộ nhớ 256 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 4990000.00::numeric(18,2), '{"dung_luong": "256 GB", "mau_sac": "Đen", "loai": "điện thoại"}'::json),
  (98, 'Ốp lưng silicone màu pastel chống bẩn cho Redmi Note 13', 'op-lung-silicone-mau-pastel-chong-ban-cho-redmi-note-13-05-0098', 'Ốp lưng silicone màu pastel chống bẩn cho Redmi Note 13 được thiết kế chuẩn xác theo kích thước máy Redmi Note 13, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Màu sắc trẻ trung mềm mịn, lớp lót microfiber bên trong êm ái và độ đàn hồi cao chống sốc nhẹ. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 140000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "Redmi Note 13", "mau_sac": "Đen"}'::json),
  (99, 'Laptop Lenovo IdeaPad Slim 3 14IAH8 i5-12450H 16GB 512GB', 'laptop-lenovo-ideapad-slim-3-14iah8-i5-12450h-16gb-512gb-05-0099', 'Laptop Lenovo IdeaPad Slim 3 14IAH8 i5-12450H 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Hiệu năng vượt tầm giá cho sinh viên lập trình và làm đồ án, độ bền đạt chuẩn quân đội MIL-STD-810H. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 13490000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (100, 'Chuột không dây Logitech Signature M650 cỡ lớn cho tay to', 'chuot-khong-day-logitech-signature-m650-co-lon-cho-tay-to-05-0100', 'Chuột không dây Logitech Signature M650 cỡ lớn cho tay to mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Con lăn SmartWheel chuyển mượt giữa cuộn chi tiết và cuộn nhanh, hông bọc cao su mềm bám tay. Chuẩn kết nối Bluetooth & Logi Bolt ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 720000.00::numeric(18,2), '{"ket_noi": "Bluetooth & Logi Bolt", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json),
  (101, 'Tai nghe Bluetooth choàng cổ Sony WI-C100 pin 25 giờ chống nước', 'tai-nghe-bluetooth-choang-co-sony-wi-c100-pin-25-gio-chong-nuoc-05-0101', 'Tai nghe Bluetooth choàng cổ Sony WI-C100 pin 25 giờ chống nước đem lại trải nghiệm âm thanh sống động cho nghe nhạc, học trực tuyến và làm việc tập trung mọi lúc mọi nơi. Điểm nổi bật: Dây đeo cổ gọn nhẹ chống rơi mất khi di chuyển, chuẩn kháng nước IPX4 và công nghệ DSEE làm nét dải cao. Tổng thời lượng pin lên đến 25 giờ, kết nối Bluetooth ổn định, đệm tai êm ái và bảo hành chính hãng 12 tháng.', 790000.00::numeric(18,2), '{"ket_noi": "Bluetooth", "thoi_luong_pin": "25 giờ", "loai": "tai nghe"}'::json),
  (102, 'Túi hộp tròn EVA đựng tai nghe choàng cổ và nút tai dự phòng', 'tui-hop-tron-eva-dung-tai-nghe-choang-co-va-nut-tai-du-phong-05-0102', 'Túi hộp tròn EVA đựng tai nghe choàng cổ và nút tai dự phòng là phụ kiện thiết yếu giúp bảo quản, vệ sinh và nâng cao độ bền cho tai nghe Sony WI-C100 & In-ear khi sử dụng và di chuyển. Điểm nổi bật: Vỏ nén EVA cứng cáp chống đè gãy dây vòng cổ, bên trong có ngăn lưới giữ gọn cáp USB-C và đệm tai. Hoàn thiện chắc chắn, nhỏ gọn dễ bỏ balo hoặc túi xách mỗi ngày.', 105000.00::numeric(18,2), '{"chat_lieu": "EVA / Phụ kiện chuẩn", "tuong_thich": "Sony WI-C100 & In-ear", "loai": "phụ kiện âm thanh"}'::json),
  (103, 'Giày chạy bộ Nike Rival Fly 3 thiết kế gọn nhẹ tập tốc độ', 'giay-chay-bo-nike-rival-fly-3-thiet-ke-gon-nhe-tap-toc-do-05-0103', 'Giày chạy bộ Nike Rival Fly 3 thiết kế gọn nhẹ tập tốc độ được thiết kế chuyên dụng cho luyện tập chạy bộ và vận động hằng ngày, tối ưu độ êm và độ bám đường. Điểm nổi bật: Đệm Zoom Air dưới mũi chân bật nhanh kết hợp cổ giày mềm ôm gót, tối ưu cho chạy sân vận động và đường phố. Thân vải lưới thoáng khí, đế chống mài mòn tốt và hỗ trợ đổi size trong 15 ngày.', 2190000.00::numeric(18,2), '{"chat_lieu": "vải lưới kỹ thuật", "size": "40", "loai": "giày chạy bộ"}'::json),
  (104, 'Bộ vệ sinh giày thể thao bàn chải lông mềm kèm dung dịch tạo bọt', 'bo-ve-sinh-giay-the-thao-ban-chai-long-mem-kem-dung-dich-tao-bot-05-0104', 'Bộ vệ sinh giày thể thao bàn chải lông mềm kèm dung dịch tạo bọt hỗ trợ tối ưu sự thoải mái, bảo vệ bàn chân và tăng hiệu quả trong mỗi buổi chạy bộ đường dài hoặc tập luyện thể thao. Điểm nổi bật: Làm sạch bùn đất trên thân lưới mesh và đế trắng nhanh chóng mà không gây ố vàng hay bung keo giày. Chất liệu bền nhẹ, thấm hút mồ hôi nhanh và dễ vệ sinh sau khi vận động.', 190000.00::numeric(18,2), '{"chat_lieu": "vải thể thao thoáng khí", "size": "150ml", "loai": "phụ kiện chạy bộ"}'::json),
  (105, 'iPhone 12 128GB chính hãng VN/A', 'iphone-12-128gb-chinh-hang-vn-a-05-0105', 'iPhone 12 128GB chính hãng VN/A là smartphone chính hãng cân bằng giữa thiết kế thanh lịch, hiệu năng mượt mà và thời lượng pin dài. Điểm nổi bật: Thiết kế viền nhôm phẳng gọn nhẹ, màn hình OLED sắc nét, hỗ trợ mạng 5G và sạc không dây MagSafe. Bộ nhớ 128 GB, hỗ trợ 2 SIM, đầy đủ kết nối hiện đại và bảo hành chính hãng 12 tháng toàn quốc.', 11990000.00::numeric(18,2), '{"dung_luong": "128 GB", "mau_sac": "Xanh Navy", "loai": "điện thoại"}'::json),
  (106, 'Ốp lưng MagSafe viền TPU lưng PC cứng cho iPhone 12', 'op-lung-magsafe-vien-tpu-lung-pc-cung-cho-iphone-12-05-0106', 'Ốp lưng MagSafe viền TPU lưng PC cứng cho iPhone 12 được thiết kế chuẩn xác theo kích thước máy iPhone 12, bảo vệ điện thoại an toàn trước va đập và trầy xước hằng ngày. Điểm nổi bật: Hỗ trợ trọn bộ phụ kiện từ tính MagSafe, khung viền giảm chấn tốt và các nút bấm cắt rãnh cực nhạy. Độ hoàn thiện sắc nét, cầm chắc tay, tháo lắp dễ dàng không làm trầy khung viền.', 195000.00::numeric(18,2), '{"chat_lieu": "TPU/PC cao cấp", "tuong_thich": "iPhone 12", "mau_sac": "Xanh Navy"}'::json),
  (107, 'Laptop ASUS Vivobook 16 X1605 i5-13500H 16GB 512GB', 'laptop-asus-vivobook-16-x1605-i5-13500h-16gb-512gb-05-0107', 'Laptop ASUS Vivobook 16 X1605 i5-13500H 16GB 512GB là dòng laptop học tập và văn phòng bền bỉ, đáp ứng mượt đa nhiệm trình duyệt, bộ ứng dụng Office và họp trực tuyến. Điểm nổi bật: Màn hình lớn 16 inch tỷ lệ 16:10 mở rộng tầm nhìn đa cửa sổ, tản nhiệt IceBlade vận hành êm ái. Cấu hình RAM 16 GB, ổ cứng SSD 512GB NVMe khởi động nhanh, cài sẵn Windows 11 bản quyền và bảo hành chính hãng 12–24 tháng.', 16790000.00::numeric(18,2), '{"ram": "16 GB", "luu_tru": "512 GB SSD", "loai": "laptop văn phòng"}'::json),
  (108, 'Chuột không dây sạc pin ASUS SmartO MD200 Silent Plus', 'chuot-khong-day-sac-pin-asus-smarto-md200-silent-plus-05-0108', 'Chuột không dây sạc pin ASUS SmartO MD200 Silent Plus mang đến cảm giác di chuột chính xác, giảm tiếng ồn và tối ưu hiệu suất làm việc cùng laptop mỗi ngày. Điểm nổi bật: Tích hợp quai móc ngón tay linh hoạt khi di chuyển giữa các phòng họp, cảm biến 4200 DPI dùng được trên kính. Chuẩn kết nối Bluetooth & 2.4 GHz ổn định, cảm biến quang học nhạy và thời lượng pin dài tiện lợi.', 1190000.00::numeric(18,2), '{"ket_noi": "Bluetooth & 2.4 GHz", "cam_bien": "quang học", "loai": "chuột máy tính"}'::json);

CREATE TEMP TABLE _recommender_seed_products (
    product_num INTEGER PRIMARY KEY,
    group_num INTEGER NOT NULL,
    local_num INTEGER NOT NULL,
    product_id UUID NOT NULL,
    shop_id UUID NOT NULL,
    category_id UUID NOT NULL,
    brand_id UUID NOT NULL,
    product_name TEXT NOT NULL,
    product_slug TEXT NOT NULL,
    product_description TEXT NOT NULL,
    product_status TEXT NOT NULL,
    variant_num INTEGER NOT NULL,
    variant_id UUID NOT NULL,
    sku TEXT NOT NULL,
    unit_price NUMERIC(18,2) NOT NULL,
    attributes JSON NOT NULL,
    variant_active BOOLEAN NOT NULL,
    quantity_on_hand INTEGER NOT NULL,
    quantity_reserved INTEGER NOT NULL
) ON COMMIT DROP;

INSERT INTO _recommender_seed_products
SELECT
    c.product_num,
    ((c.product_num - 1) % 8) + 1 AS group_num,
    ((c.product_num - 1) / 8) + 1 AS local_num,
    ('00000005-0000-0000-0007-' || lpad(c.product_num::text, 12, '0'))::uuid,
    CASE
      WHEN c.product_num = 99 THEN '00000005-0000-0000-0004-000000000001'::uuid
      WHEN c.product_num BETWEEN 104 AND 105 THEN '00000005-0000-0000-0004-000000000002'::uuid
      WHEN c.product_num BETWEEN 106 AND 107 THEN '00000005-0000-0000-0004-000000000003'::uuid
      WHEN c.product_num = 108 THEN '00000005-0000-0000-0004-000000000004'::uuid
      ELSE ('00000003-0000-0000-0004-' || lpad((((((c.product_num - 1) % 8)) + 1))::text, 12, '0'))::uuid
    END,
    CASE
      WHEN c.product_num = 102 THEN '00000005-0000-0000-0005-000000000009'::uuid
      WHEN c.product_num = 103 THEN '00000005-0000-0000-0005-000000000010'::uuid
      ELSE ('00000005-0000-0000-0005-' || lpad((((c.product_num - 1) % 8 + 1))::text, 12, '0'))::uuid
    END,
    CASE ((c.product_num - 1) % 8) + 1
      WHEN 1 THEN '00000003-0000-0000-0006-000000000002'::uuid
      WHEN 2 THEN '00000003-0000-0000-0006-000000000002'::uuid
      WHEN 3 THEN '00000003-0000-0000-0006-000000000005'::uuid
      WHEN 4 THEN '00000003-0000-0000-0006-000000000010'::uuid
      WHEN 5 THEN '00000003-0000-0000-0006-000000000003'::uuid
      WHEN 6 THEN '00000003-0000-0000-0006-000000000003'::uuid
      WHEN 7 THEN '00000003-0000-0000-0006-000000000006'::uuid
      ELSE '00000003-0000-0000-0006-000000000007'::uuid
    END,
    c.product_name,
    c.product_slug,
    c.product_description,
    CASE
      WHEN c.product_num = 97 THEN 'draft'
      WHEN c.product_num = 98 THEN 'rejected'
      ELSE 'approved'
    END,
    CASE WHEN c.product_num BETWEEN 1 AND 96 THEN 2 ELSE 1 END,
    ('00000005-0000-0000-0009-' || lpad((c.product_num * 2 - 1)::text, 12, '0'))::uuid,
    'NAOH-05-' || lpad(c.product_num::text, 4, '0') || '-A',
    c.unit_price,
    c.attributes,
    CASE WHEN c.product_num IN (100,108) THEN FALSE ELSE TRUE END,
    CASE WHEN c.product_num = 101 THEN 0 ELSE 24 + (c.product_num % 30) END,
    CASE WHEN c.product_num = 101 THEN 0 WHEN c.product_num % 9 = 0 THEN 2 ELSE 0 END
FROM _rec_curated_items c;

-- All products get their parent product row. The 12 excluded cases cover:
-- draft (97), rejected (98), inactive shop (99), inactive variant (100),
-- zero stock (101), inactive categories (102..103), inactive shops (104..105),
-- vacation shops (106..107), and no active variants (108).
INSERT INTO products (
    id, shop_id, category_id, brand_id, name, slug, description, status,
    published_at, created_at, updated_at
)
SELECT product_id, shop_id, category_id, brand_id, product_name,
       product_slug,
       product_description, product_status,
       CASE WHEN product_status = 'approved' THEN NOW() - INTERVAL '90 days' ELSE NULL END,
       NOW() - INTERVAL '100 days', NOW()
FROM _recommender_seed_products
ON CONFLICT (id) DO UPDATE SET
  brand_id = EXCLUDED.brand_id,
  name = EXCLUDED.name,
  slug = EXCLUDED.slug,
  description = EXCLUDED.description,
  updated_at = NOW();

-- 96 recommendation-eligible products have two variants each; excluded cases
-- have one. Variants are deterministic and attributes are valid JSON.
INSERT INTO product_variants (id, product_id, sku, price, attributes, is_active)
SELECT variant_id, product_id, sku, unit_price, attributes, variant_active
FROM _recommender_seed_products
UNION ALL
SELECT ('00000005-0000-0000-0009-' || lpad((product_num * 2)::text, 12, '0'))::uuid,
       product_id,
       'NAOH-05-' || lpad(product_num::text, 4, '0') || '-B',
       unit_price + 10000,
       (attributes::jsonb || jsonb_build_object('mau_sac', 'Trắng'))::json,
       TRUE
FROM _recommender_seed_products
WHERE product_num <= 96
ON CONFLICT (id) DO UPDATE SET
  sku = EXCLUDED.sku,
  attributes = EXCLUDED.attributes;

INSERT INTO product_images (id, product_id, variant_id, url, sort_order)
SELECT ('00000005-0000-0000-0010-' || lpad(product_num::text, 12, '0'))::uuid,
       product_id,
       variant_id,
       CASE group_num
         WHEN 1 THEN '{CAT_IMAGES[1]}'
         WHEN 2 THEN '{CAT_IMAGES[1]}'
         WHEN 3 THEN '{CAT_IMAGES[2]}'
         WHEN 4 THEN '{CAT_IMAGES[2]}'
         WHEN 5 THEN '{CAT_IMAGES[3]}'
         WHEN 6 THEN '{CAT_IMAGES[3]}'
         ELSE '{CAT_IMAGES[8]}'
       END,
       0
FROM _recommender_seed_products
ON CONFLICT (id) DO UPDATE SET url = EXCLUDED.url;

-- Inventory for every seeded variant; the inactive/zero-stock scenarios are
-- intentional test cases, not malformed foreign-key data.
INSERT INTO inventories (
    id, variant_id, quantity_on_hand, quantity_reserved, created_at, updated_at
)
SELECT ('00000005-0000-0000-0011-' || lpad((product_num * 2 - 1)::text, 12, '0'))::uuid,
       variant_id, quantity_on_hand, quantity_reserved,
       NOW() - INTERVAL '100 days', NOW() - INTERVAL '1 day'
FROM _recommender_seed_products
UNION ALL
SELECT ('00000005-0000-0000-0011-' || lpad((product_num * 2)::text, 12, '0'))::uuid,
       ('00000005-0000-0000-0009-' || lpad((product_num * 2)::text, 12, '0'))::uuid,
       quantity_on_hand, quantity_reserved,
       NOW() - INTERVAL '100 days', NOW() - INTERVAL '1 day'
FROM _recommender_seed_products
WHERE product_num <= 96
ON CONFLICT (variant_id) DO NOTHING;

-- Marketplace checkout plan. Each basket uses a recurring complementary pair:
-- phone/case, laptop/mouse, headphones/case, running shoes/socks. Checkout IDs
-- are the basket key, and each item is placed under its owning shop order.
CREATE TEMP TABLE _recommender_seed_orders (
    order_num INTEGER PRIMARY KEY,
    order_id UUID NOT NULL,
    user_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    order_status TEXT NOT NULL,
    product_a_num INTEGER NOT NULL,
    product_b_num INTEGER NOT NULL,
    product_c_num INTEGER,
    status_a TEXT NOT NULL,
    status_b TEXT NOT NULL
) ON COMMIT DROP;

INSERT INTO _recommender_seed_orders
SELECT
    n,
    ('00000005-0000-0000-0020-' || lpad(n::text, 12, '0'))::uuid,
    ('00000005-0000-0000-0001-' || lpad((CASE
      WHEN n <= 320 THEN (((n - 1) % 60) + 1)
      WHEN n <= 340 THEN 61 + ((n - 321) % 10)
      ELSE 71 + ((n - 341) % 10)
    END)::text, 12, '0'))::uuid,
    date_trunc('day', NOW()) - INTERVAL '90 days' + (n % 80) * INTERVAL '1 day',
    CASE
      WHEN n <= 320 THEN 'COMPLETED'
      WHEN n <= 340 THEN 'COMPLETED'
      WHEN n <= 348 THEN 'CANCELLED'
      WHEN n <= 360 THEN 'PENDING'
      WHEN n <= 380 THEN 'IN_PROGRESS'
      WHEN n <= 392 THEN 'IN_PROGRESS'
      ELSE 'CANCELLED'
    END,
    (((((n - 1) / 4) % 12)) * 8) + (((((n - 1) % 4) * 2) + 1)),
    (((((n - 1) / 4) % 12)) * 8) + (((((n - 1) % 4) * 2) + 2)),
    CASE WHEN n % 5 = 0 THEN (((((n - 1) / 4) % 12 + 1) % 12) * 8) + (((((n - 1) % 4) * 2) + 1)) ELSE NULL END,
    CASE
      WHEN n <= 320 THEN 'DELIVERED'
      WHEN n <= 340 THEN 'DELIVERED'
      WHEN n <= 348 THEN 'CANCELLED'
      WHEN n <= 360 THEN 'PENDING'
      WHEN n <= 368 THEN 'CONFIRMED'
      WHEN n <= 380 THEN 'PROCESSING'
      WHEN n <= 392 THEN 'SHIPPED'
      ELSE 'CANCELLED'
    END,
    CASE
      WHEN n <= 320 THEN 'DELIVERED'
      WHEN n <= 340 THEN 'CANCELLED'
      WHEN n <= 348 THEN 'CANCELLED'
      WHEN n <= 360 THEN 'PENDING'
      WHEN n <= 368 THEN 'CONFIRMED'
      WHEN n <= 380 THEN 'PROCESSING'
      WHEN n <= 392 THEN 'SHIPPED'
      ELSE 'CANCELLED'
    END
FROM generate_series(1,400) AS g(n);

-- Orders: 1..320 complete delivered, 321..340 mixed (one delivered and one
-- cancelled shop order), and 341..400 have no delivered shop order.
INSERT INTO orders (
    id, order_number, user_id, status, total_amount, shipping_address_snapshot,
    idempotency_key, checkout_request_hash, shipping_amount, shipping_policy,
    created_at, updated_at
)
SELECT order_id,
       'MLREC-ORD-' || lpad(order_num::text, 6, '0'),
       user_id, order_status,
       totals.total_amount,
       json_build_object(
         'recipient_name', COALESCE((SELECT u.full_name FROM users u WHERE u.id = seeded.user_id), 'Khách hàng NAOH'),
         'recipient_phone', '0985000000',
         'province', 'TP. Hồ Chí Minh', 'district', 'Quận Bình Thạnh',
         'ward', 'Phường 25', 'address_line', 'Số ' || (order_num % 200 + 15) || ' Đường Điện Biên Phủ'
       ),
       ('00000005-0000-0000-0099-' || lpad(order_num::text, 12, '0'))::uuid,
       md5('recommender_recommendation_checkout_' || order_num::text),
       0.00, 'FREE_SHIPPING', created_at, created_at + INTERVAL '2 days'
FROM _recommender_seed_orders seeded
CROSS JOIN LATERAL (
    SELECT COALESCE(SUM(
        p.unit_price * CASE
          WHEN line.line_num = 1 AND seeded.order_num % 11 = 0 THEN 2
          ELSE 1
        END
    ), 0)::numeric(18,2) AS total_amount
    FROM (VALUES
      (1, seeded.product_a_num),
      (2, seeded.product_b_num),
      (3, CASE WHEN seeded.order_num <= 340 THEN seeded.product_c_num ELSE NULL END)
    ) AS line(line_num, product_num)
    JOIN _recommender_seed_products p ON p.product_num = line.product_num
) totals
ON CONFLICT (id) DO NOTHING;

-- Add one shop-order per purchased shop. All orders pair adjacent shop groups;
-- mixed orders mark the first shop delivered and the second cancelled.
CREATE TEMP TABLE _recommender_seed_shop_orders (
    order_num INTEGER NOT NULL,
    part_num INTEGER NOT NULL,
    shop_order_id UUID PRIMARY KEY,
    order_id UUID NOT NULL,
    shop_id UUID NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
) ON COMMIT DROP;

INSERT INTO _recommender_seed_shop_orders
SELECT o.order_num, part.part_num,
       ('00000005-0000-0000-0021-' || lpad((o.order_num * 2 - 2 + part.part_num)::text, 12, '0'))::uuid,
       o.order_id,
       ('00000003-0000-0000-0004-' || lpad(part.group_num::text, 12, '0'))::uuid,
       CASE
         WHEN o.order_num BETWEEN 301 AND 340 AND part.part_num = 2 THEN 'CANCELLED'
         ELSE o.status_a
       END,
       o.created_at
FROM _recommender_seed_orders o
CROSS JOIN LATERAL (
    VALUES
      (1, ((o.product_a_num - 1) % 8) + 1),
      (2, ((o.product_b_num - 1) % 8) + 1)
) AS part(part_num, group_num)
WHERE o.order_num <= 400
ON CONFLICT (shop_order_id) DO NOTHING;

INSERT INTO shop_orders (
    id, order_id, shop_id, status, subtotal_amount, created_at, updated_at
)
SELECT so.shop_order_id, so.order_id, so.shop_id, so.status,
       COALESCE(SUM(
         CASE WHEN so.part_num = 1 THEN p_a.unit_price ELSE p_b.unit_price END
       ), 0),
       so.created_at,
       so.created_at + CASE WHEN so.status = 'DELIVERED' THEN INTERVAL '2 days' ELSE INTERVAL '1 day' END
FROM _recommender_seed_shop_orders so
JOIN _recommender_seed_orders o ON o.order_num = so.order_num
JOIN _recommender_seed_products p_a ON p_a.product_num = o.product_a_num
JOIN _recommender_seed_products p_b ON p_b.product_num = o.product_b_num
GROUP BY so.shop_order_id, so.order_id, so.shop_id, so.status, so.created_at,
         so.part_num, p_a.unit_price, p_b.unit_price
ON CONFLICT (id) DO NOTHING;

-- Put one line for each side of the co-purchase pair into its own seller order.
-- A third occasional item adds realistic variation without breaking the pair.
INSERT INTO order_items (
    id, shop_order_id, product_id, variant_id, product_name, sku_snapshot,
    attributes_snapshot, unit_price, quantity, total_amount
)
SELECT
    ('00000005-0000-0000-0022-' || lpad((o.order_num * 4 - 4 + line.line_num)::text, 12, '0'))::uuid,
    so.shop_order_id,
    p.product_id,
    p.variant_id,
    p.product_name,
    p.sku,
    p.attributes,
    p.unit_price,
    CASE WHEN o.order_num % 11 = 0 AND line.line_num = 1 THEN 2 ELSE 1 END,
    p.unit_price * CASE WHEN o.order_num % 11 = 0 AND line.line_num = 1 THEN 2 ELSE 1 END
FROM _recommender_seed_orders o
JOIN LATERAL (
    VALUES (1, o.product_a_num), (2, o.product_b_num)
) AS line(line_num, product_num) ON TRUE
JOIN _recommender_seed_shop_orders so
  ON so.order_num = o.order_num AND so.part_num = line.line_num
JOIN _recommender_seed_products p ON p.product_num = line.product_num
ON CONFLICT (id) DO NOTHING;

INSERT INTO order_items (
    id, shop_order_id, product_id, variant_id, product_name, sku_snapshot,
    attributes_snapshot, unit_price, quantity, total_amount
)
SELECT
    ('00000005-0000-0000-0022-' || lpad((o.order_num * 4 - 1)::text, 12, '0'))::uuid,
    so.shop_order_id,
    p.product_id,
    p.variant_id,
    p.product_name,
    p.sku,
    p.attributes,
    p.unit_price,
    1,
    p.unit_price
FROM _recommender_seed_orders o
JOIN _recommender_seed_products p ON p.product_num = o.product_c_num
JOIN _recommender_seed_shop_orders so
  ON so.order_num = o.order_num
 AND so.part_num = 1
 AND so.status = 'DELIVERED'
WHERE o.product_c_num IS NOT NULL
  AND o.order_num <= 340
ON CONFLICT (id) DO NOTHING;

-- Adjust each marketplace total to the inserted line totals; shipping is free.
UPDATE orders o
SET total_amount = totals.total_amount,
    updated_at = o.updated_at
FROM (
    SELECT so.order_id, COALESCE(SUM(oi.total_amount),0)::numeric(18,2) AS total_amount
    FROM shop_orders so
    JOIN order_items oi ON oi.shop_order_id = so.id
    WHERE so.id IN (
      SELECT shop_order_id FROM _recommender_seed_shop_orders
    )
    GROUP BY so.order_id
) totals
WHERE o.id = totals.order_id;

-- Make shop-order subtotals match their own order lines.
UPDATE shop_orders so
SET subtotal_amount = totals.subtotal_amount
FROM (
    SELECT oi.shop_order_id, SUM(oi.total_amount)::numeric(18,2) AS subtotal_amount
    FROM order_items oi
    WHERE oi.shop_order_id IN (SELECT shop_order_id FROM _recommender_seed_shop_orders)
    GROUP BY oi.shop_order_id
) totals
WHERE so.id = totals.shop_order_id;

-- State history and shipment rows make the delivered seed auditable and coherent.
INSERT INTO order_status_histories (
    id, shop_order_id, changed_by, old_status, new_status, changed_at
)
SELECT
    ('00000005-0000-0000-0023-' || lpad((order_num * 2 - 2 + part_num)::text, 12, '0'))::uuid,
    shop_order_id,
    ('00000003-0000-0000-0001-000000000002')::uuid,
    'PENDING', status,
    CASE WHEN status = 'DELIVERED' THEN created_at + INTERVAL '2 days' ELSE created_at + INTERVAL '1 day' END
FROM _recommender_seed_shop_orders
ON CONFLICT (id) DO NOTHING;

INSERT INTO shipments (
    id, shop_order_id, tracking_number, carrier, status, created_at, updated_at
)
SELECT
    ('00000005-0000-0000-0024-' || lpad((order_num * 2 - 2 + part_num)::text, 12, '0'))::uuid,
    shop_order_id,
    'MLREC-TRACK-' || lpad(order_num::text, 6, '0') || '-' || part_num,
    'GiaoHangNhanh',
    CASE WHEN status = 'DELIVERED' THEN 'DELIVERED' ELSE status END,
    created_at,
    CASE WHEN status = 'DELIVERED' THEN created_at + INTERVAL '2 days' ELSE created_at + INTERVAL '1 day' END
FROM _recommender_seed_shop_orders
WHERE status IN ('DELIVERED','SHIPPED')
ON CONFLICT (id) DO NOTHING;

-- COD is intentionally left pending, including after delivery, per backend policy.
INSERT INTO payments (id, order_id, method, amount, status, created_at, updated_at)
SELECT
    ('00000005-0000-0000-0025-' || lpad(order_num::text, 12, '0'))::uuid,
    o.id,
    'COD',
    o.total_amount,
    'PENDING',
    seeded.created_at,
    seeded.created_at + INTERVAL '1 day'
FROM _recommender_seed_orders seeded
JOIN orders o ON o.id = seeded.order_id
ON CONFLICT (id) DO NOTHING;

-- Add one visible review for each delivered order item in this seed. Reviews
-- must belong to the same customer and product as the delivered purchase, and
-- order_item_id is unique, so this remains safe on repeated runs.
INSERT INTO product_reviews (
    id, user_id, product_id, order_item_id, rating, comment, status,
    created_at, updated_at
)
SELECT
    ('00000005-0000-0000-0026-' || substr(oi.id::text, 25, 12))::uuid,
    o.user_id,
    oi.product_id,
    oi.id,
    CASE WHEN (substr(oi.id::text, 25, 12)::bigint % 7) = 0 THEN 3
         WHEN (substr(oi.id::text, 25, 12)::bigint % 4) = 0 THEN 4
         ELSE 5
    END,
    CASE
      WHEN (substr(oi.id::text, 25, 12)::bigint % 7) = 0
        THEN 'Sản phẩm dùng ổn định, hoàn thiện tốt và đúng với thông số mô tả của shop.'
      WHEN (substr(oi.id::text, 25, 12)::bigint % 4) = 0
        THEN 'Sản phẩm đúng nhu cầu sử dụng hằng ngày, đóng gói chống sốc cẩn thận và giao nhanh.'
      ELSE 'Rất hài lòng với chất lượng sản phẩm, đúng phân loại đã chọn và phục vụ chu đáo.'
    END,
    'visible',
    so.updated_at + INTERVAL '1 day',
    so.updated_at + INTERVAL '1 day'
FROM order_items oi
JOIN shop_orders so ON so.id = oi.shop_order_id
JOIN orders o ON o.id = so.order_id
WHERE oi.id::text LIKE '00000005-0000-0000-0022-%'
  AND so.status = 'DELIVERED'
ON CONFLICT (order_item_id) DO UPDATE SET comment = EXCLUDED.comment, updated_at = NOW();

-- Sync existing order_items, shipments, and order addresses on re-run
UPDATE order_items oi
SET product_name = p.name,
    sku_snapshot = v.sku,
    attributes_snapshot = v.attributes
FROM products p, product_variants v
WHERE oi.id::text LIKE '00000005-0000-0000-0022-%'
  AND p.id = oi.product_id
  AND v.id = oi.variant_id;

UPDATE shipments
SET carrier = 'GiaoHangNhanh', updated_at = NOW()
WHERE id::text LIKE '00000005-0000-0000-0024-%' AND carrier <> 'GiaoHangNhanh';

UPDATE orders o
SET shipping_address_snapshot = json_build_object(
      'recipient_name', u.full_name,
      'recipient_phone', u.phone,
      'province', 'TP. Hồ Chí Minh',
      'district', 'Quận Bình Thạnh',
      'ward', 'Phường 25',
      'address_line', 'Số 120 Đường Điện Biên Phủ'
    )
FROM users u
WHERE o.id::text LIKE '00000005-0000-0000-0020-%'
  AND u.id = o.user_id;

-- Summary checks: fail and roll back if the seed's intended shape was not made.
DO $$
DECLARE
    seeded_products INTEGER;
    seeded_orders INTEGER;
    delivered_checkouts INTEGER;
    delivered_pairs INTEGER;
    seeded_reviews INTEGER;
    reviewed_eligible_products INTEGER;
BEGIN
    SELECT COUNT(*) INTO seeded_products
    FROM products
    WHERE id BETWEEN '00000005-0000-0000-0007-000000000001'::uuid
                 AND '00000005-0000-0000-0007-000000000108'::uuid;
    IF seeded_products <> 108 THEN
        RAISE EXCEPTION 'recommender seed expected 108 products, found %', seeded_products;
    END IF;

    SELECT COUNT(*) INTO seeded_orders
    FROM orders
    WHERE id BETWEEN '00000005-0000-0000-0020-000000000001'::uuid
                 AND '00000005-0000-0000-0020-000000000400'::uuid;
    IF seeded_orders <> 400 THEN
        RAISE EXCEPTION 'recommender seed expected 400 orders, found %', seeded_orders;
    END IF;

    SELECT COUNT(DISTINCT so.order_id) INTO delivered_checkouts
    FROM shop_orders so
    JOIN orders o ON o.id = so.order_id
    WHERE o.id BETWEEN '00000005-0000-0000-0020-000000000001'::uuid
                   AND '00000005-0000-0000-0020-000000000400'::uuid
      AND so.status = 'DELIVERED';
    IF delivered_checkouts <> 340 THEN
        RAISE EXCEPTION 'recommender seed expected 340 checkouts with delivered items, found %', delivered_checkouts;
    END IF;

    IF EXISTS (
      SELECT 1
      FROM orders o
      JOIN shop_orders so ON so.order_id = o.id
      WHERE o.id BETWEEN '00000005-0000-0000-0020-000000000001'::uuid
                     AND '00000005-0000-0000-0020-000000000400'::uuid
      GROUP BY o.id
      HAVING o.total_amount <> SUM(so.subtotal_amount)
    ) THEN
      RAISE EXCEPTION 'recommender seed has marketplace totals that differ from shop-order subtotals';
    END IF;

    SELECT COUNT(*) INTO delivered_pairs
    FROM (
      SELECT so.order_id
      FROM shop_orders so
      JOIN order_items oi ON oi.shop_order_id = so.id
      WHERE so.order_id BETWEEN '00000005-0000-0000-0020-000000000001'::uuid
                            AND '00000005-0000-0000-0020-000000000340'::uuid
        AND so.status = 'DELIVERED'
      GROUP BY so.order_id
      HAVING COUNT(DISTINCT oi.product_id) >= 2
    ) pairs;
    IF delivered_pairs < 300 THEN
        RAISE EXCEPTION 'recommender seed expected at least 300 delivered baskets with pairs, found %', delivered_pairs;
    END IF;

    -- Enforce product/variant ownership so no order line points across products.
    SELECT COUNT(*) INTO seeded_reviews
    FROM product_reviews r
    JOIN order_items oi ON oi.id = r.order_item_id
    WHERE oi.id::text LIKE '00000005-0000-0000-0022-%'
      AND r.status = 'visible';
    IF seeded_reviews < 300 THEN
      RAISE EXCEPTION 'recommender seed expected at least 300 visible reviews, found %', seeded_reviews;
    END IF;

    SELECT COUNT(DISTINCT r.product_id) INTO reviewed_eligible_products
    FROM product_reviews r
    JOIN products p ON p.id = r.product_id
    WHERE r.status = 'visible'
      AND r.product_id BETWEEN '00000005-0000-0000-0007-000000000001'::uuid
                           AND '00000005-0000-0000-0007-000000000096'::uuid;
    IF reviewed_eligible_products <> 96 THEN
      RAISE EXCEPTION 'recommender seed expected visible reviews on all 96 eligible products, found %', reviewed_eligible_products;
    END IF;

    IF EXISTS (
      SELECT 1
      FROM order_items oi
      JOIN products p ON p.id = oi.product_id
      JOIN product_variants v ON v.id = oi.variant_id
      WHERE oi.id BETWEEN '00000005-0000-0000-0022-000000000001'::uuid
                      AND '00000005-0000-0000-0022-000000000999'::uuid
        AND p.id <> v.product_id
    ) THEN
      RAISE EXCEPTION 'recommender seed contains an order item whose variant belongs to another product';
    END IF;
END $$;

COMMIT;
