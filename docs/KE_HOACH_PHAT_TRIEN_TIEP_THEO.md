# KẾ HOẠCH PHÁT TRIỂN TIẾP THEO (PROJECT ROADMAP & TODO)
*Hệ thống Bán sách Trực tuyến Tích hợp Gợi ý Thông minh — BookRunner*  
*Cập nhật lần cuối: 23/12/2026*

---

## 📌 I. TỔNG QUAN TÌNH TRẠNG HIỆN TẠI (SYSTEM STATUS)

| Hạng mục | Công nghệ | Trạng thái hiện tại |
| :--- | :--- | :--- |
| **Backend API** | Spring Boot 4.1.1, Java 17 | ✅ Chạy ổn định, JWT auth, CRUD sách/đơn hàng/đánh giá, tích hợp VNPay Sandbox, Notification System, API gợi ý phục vụ tốt. |
| **RecSys Microservice** | Python 3.12+, FastAPI | ✅ Implicit ALS, Content-Based (TF-IDF), Item-Item Co-Purchase, Weighted Hybrid, Framework đánh giá (Precision, Recall, NDCG). |
| **Frontend Web** | React 19, Vite 8 | ✅ Giao diện mượt mà, phân quyền Admin/Customer, responsive, tự động chuyển đổi Sách bán chạy / Gợi ý cá nhân hóa, chuông thông báo. |
| **Dữ liệu & Hình ảnh** | MariaDB / MySQL (XAMPP) | ✅ 102 cuốn sách thật tiếng Việt qua 7 danh mục, 102 ảnh bìa cục bộ chất lượng cao (`/images/books/{id}.jpg`). |
| **Các lỗi vừa xử lý** | Database & RecSys | ✅ Sửa triệt để lỗi ngày tháng `0000-00-00 00:00:00` gây crash JDBC 500.<br>✅ Khắc phục mục "Gợi ý dành cho bạn" bị ẩn.<br>✅ Tắt Fallback danh mục sai lệch cho "Thường được mua cùng", dọn sạch dữ liệu đơn hàng ảo cũ. |

---

## 📋 II. DANH SÁCH VIỆC CẦN LÀM (TODO CHECKLIST)

### GIAI ĐOẠN 1: NGẮN HẠN (HOÀN THIỆN NGHIỆP VỤ & TRẢI NGHIỆM TRỰC QUAN)

- [x] **1. Tự động hóa lịch tái huấn luyện mô hình RecSys (Scheduled Task / Cron)**
  - **Mục tiêu**: Thay vì Admin phải bấm nút Train thủ công, hệ thống tự động chạy định kỳ.
  - **Đã hoàn thành**:
    - Thêm `RecSysScheduledTrainer.java` với `@Scheduled(cron = "${app.recsys.training-cron:0 0 2 * * ?}")` (2:00 sáng hàng ngày).
    - Cấu hình linh hoạt qua `application.yaml` và `RecSysProperties.java` (`trainingCron`, `autoTrainingEnabled`).
    - Bắt lỗi ngoại lệ an toàn khi microservice FastAPI tạm thời offline, không làm gián đoạn Backend.
    - Bộ Unit Test `RecSysScheduledTrainerTest` (100% Passed).
  - **File liên quan**: `book-runner/src/main/java/com/example/bookrunner/scheduler/RecSysScheduledTrainer.java`, `RecSysProperties.java`.

- [x] **2. Tạo dữ liệu mua chung thực tế để kiểm chứng mục "Thường được mua cùng"**
  - **Mục tiêu**: Xác thực mục *Thường được mua cùng* tự động xuất hiện trên UI khi có đơn hàng thật chứa $\ge 2$ cuốn sách.
  - **Đã hoàn thành**:
    - Xây dựng script `seed_realistic_orders_and_copurchase.py` tạo 19 đơn hàng thật (`DELIVERED`, `PAID`) với 43 sản phẩm và ghi nhận tương tác `BUY` vào `user_book_interactions`.
    - Chạy thuật toán `co_purchase.py` tính toán Cosine Similarity sinh ra **873 cặp sách mua cùng** (`ALSO_BOUGHT`) trong `book_similarities`.
    - Kiểm tra giao diện chi tiết sách hiển thị tự nhiên các cặp sách liên kết cao.
  - **File liên quan**: `TT_Goi_y/scripts/seed_realistic_orders_and_copurchase.py`, `TT_Goi_y/app/algorithms/co_purchase.py`.

- [x] **3. Hoàn thiện bộ lọc & tìm kiếm nâng cao ở Frontend (`BooksPage.jsx`)**
  - **Mục tiêu**: Người dùng dễ dàng lọc và tìm kiếm sách theo nhu cầu thực tế.
  - **Đã hoàn thành**:
    - Thanh tìm kiếm tức thì với Debounced Search (400ms) kèm nút xóa nhanh từ khóa.
    - Thanh danh mục dạng Pills trực quan, chuyển đổi danh mục 1-click.
    - Lọc khoảng giá nhanh với các Preset Chip (< 100k, 100k-200k, 200k-500k, > 500k) và ô nhập tùy biến Min-Max VNĐ.
    - Đồng bộ tham số URL, Sort selector đa tiêu chí và danh sách Filter Tags có thể gỡ từng điều kiện.
  - **File liên quan**: `Front_End/src/pages/public/BooksPage.jsx`, `Front_End/src/pages/public/BooksPage.css`.

---

### GIAI ĐOẠN 2: TRUNG HẠN (TỐI ƯU HÓA HIỆU NĂNG & THUẬT TOÁN REC-SYS)

- [x] **4. Triển khai thuật toán Gợi ý Lai ghép (Hybrid Recommender System)**
  - **Mục tiêu**: Kết hợp ưu điểm của cả Collaborative Filtering (ALS) và Content-Based (CBF).
  - **Đã hoàn thành**:
    - Xây dựng module `hybrid.py` thực thi thuật toán Weighted Hybrid:
      $$\text{Score}_{Hybrid}(u, i) = \alpha_i \cdot \text{Norm}(\text{Score}_{ALS}(u, i)) + (1 - \alpha_i) \cdot \text{Score}_{CBF}(u, i)$$
    - Giải quyết triệt để bài toán **Item Cold-Start** bằng cơ chế Dynamic Item Confidence Weighting: $\alpha_i = \alpha \cdot \min(1.0, \frac{C_i}{\text{threshold}})$. Sách mới chưa có tương tác được gợi ý 100% theo nội dung tương đồng với hồ sơ sở thích của người dùng.
    - Tích hợp vào `TrainingService.train_all()` và router endpoint `POST /api/recsys/train/hybrid`.
    - Đã huấn luyện và sinh thành công 100 bản ghi gợi ý cá nhân hóa `HYBRID` ghi vào `user_recommendations` (`recommendation_type = 'FOR_YOU'`).
  - **File liên quan**: `TT_Goi_y/app/algorithms/hybrid.py`, `TT_Goi_y/app/services/training_service.py`, `TT_Goi_y/app/api/recsys_router.py`.

- [x] **5. Kích hoạt và kiểm thử Redis Caching thực tế**
  - **Mục tiêu**: Giảm tải truy vấn MySQL khi hàng nghìn người cùng truy cập trang chủ và trang chi tiết sách, bảo đảm dữ liệu luôn tươi mới và không bị kẹt cache khi sách thay đổi.
  - **Đã hoàn thành**:
    - Khởi chạy Redis Server bằng Docker container `bookrunner-redis` (`redis:alpine`) trên cổng chuẩn `6379` với chính sách `--restart always`.
    - Chuẩn hóa cấu hình `CacheConfig.java` cho Spring Data Redis 4.1.1 (Jackson 3): dùng `GenericJacksonJsonRedisSerializer.builder().build()`, loại bỏ unsafe default typing gây lỗi deserializer đa hình trên `List<BookResponseDTO>`.
    - Xây dựng dịch vụ quản lý Cache Eviction tập trung `RecSysCacheService` / `RecSysCacheServiceImpl`:
      - `evictTrending()`: Tự động xóa cache sách bán chạy khi phát sinh đơn hàng mới, hủy đơn, thanh toán VNPay, hoặc khi người dùng đăng/sửa đánh giá sao.
      - `evictRelatedAndFbt(bookId)`: Làm sạch gợi ý sách liên quan và mua kèm khi sách thay đổi thông tin hoặc danh mục.
      - `evictAllOnBookChange(bookId)`: Làm sạch toàn bộ các gợi ý phụ thuộc khi cập nhật sách.
      - `evictAllOnBookDelete()`: Xóa sạch cache gợi ý khi xóa mềm hoặc khôi phục sách, triệt tiêu nguy cơ hiển thị sách đã ngừng kinh doanh.
      - `clearAllRecSysCaches()`: Làm mới toàn bộ cache gợi ý sau mỗi lần mô hình AI tái huấn luyện hoàn tất (`RecSysAdminServiceImpl`).
    - Hỗ trợ cơ chế đồng bộ `redisCache.invalidate()` và tự động fallback sang RAM (`ConcurrentMapCacheManager`) khi không kết nối được Redis, đảm bảo hệ thống không bao giờ crash.
    - Xây dựng bộ Integration Test `RedisCacheIntegrationTest` kết nối trực tiếp Redis live, xác thực đầy đủ các thao tác: Put, Get List DTO, Evict từng key, Clear namespace; toàn bộ 74/74 tests của Backend vượt qua 100%.
  - **File liên quan**: `book-runner/src/main/java/com/example/bookrunner/config/CacheConfig.java`, `book-runner/src/main/java/com/example/bookrunner/service/RecSysCacheService.java`, `book-runner/src/main/java/com/example/bookrunner/service/impl/RecSysCacheServiceImpl.java`, `book-runner/src/test/java/com/example/bookrunner/config/RedisCacheIntegrationTest.java`.

- [x] **6. Hệ thống Thông báo tương tác (Notification System)**
  - **Mục tiêu**: Giữ chân người dùng quay lại ứng dụng.
  - **Đã hoàn thành**:
    - Entity `Notification`, enum `NotificationType`, `NotificationRepository`, `NotificationResponseDTO`.
    - `NotificationService` / `NotificationServiceImpl` và `NotificationController` (`/api/v1/notifications`, `/unread-count`, `/{id}/read`, `/read-all`).
    - Gắn tự động vào `OrderServiceImpl` (tạo đơn, hủy đơn, Admin cập nhật trạng thái đơn).
    - Frontend: `notificationApi.js` và UI chuông thông báo + dropdown trong `Navbar.jsx`.
  - **File liên quan**: `backend/src/main/java/com/example/bookrunner/service/NotificationService.java`, `frontend/src/components/layout/Navbar.jsx`.

---

### GIAI ĐOẠN 3: DÀI HẠN (PRODUCTION READINESS & TRIỂN KHAI THỰC TẾ)

- [ ] **7. Chuyển dịch hình ảnh sách lên Cloud Storage (Cloudinary / AWS S3)**
  - **Mục tiêu**: Tiết kiệm dung lượng và băng thông máy chủ khi đưa lên môi trường thật.
  - **Công việc**:
    - Viết script đồng bộ toàn bộ 102 ảnh sách từ `Front_End/public/images/books/` lên bucket Cloudinary/S3.
    - Cập nhật trường `cover_image_url` trong bảng `books` sang URL CDN (ví dụ `https://res.cloudinary.com/...`).
    - Thêm chức năng cho Admin upload ảnh trực tiếp lên Cloud khi thêm sách mới.

- [x] **8. Đóng gói hệ thống bằng Docker Compose**
  - **Mục tiêu**: Triển khai toàn bộ hệ thống lên VPS/Cloud chỉ bằng 1 câu lệnh `docker compose up -d`.
  - **Đã hoàn thành**:
    - `frontend/Dockerfile` (multi-stage build tĩnh phục vụ qua Nginx + `frontend/nginx.conf`).
    - `backend/Dockerfile` (multi-stage build JDK 17 -> JRE 17 Alpine).
    - `recsys/Dockerfile` (Python 3.12 Slim + Scikit-learn + Implicit).
    - `docker-compose.yml` định nghĩa mạng nội bộ và volume lưu trữ MySQL 8 & Redis.

- [x] **9. Thiết lập CI/CD Pipeline (GitHub Actions)**
  - **Mục tiêu**: Tự động kiểm tra chất lượng mã nguồn mỗi khi có code mới.
  - **Đã hoàn thành**:
    - `.github/workflows/ci.yml` chạy song song 3 job:
      - Backend: `./gradlew test --no-daemon`
      - Frontend: `npm run lint` + `npm run build`
      - RecSys: `python -m compileall -q app` (có thể nâng cấp thêm `pytest` sau)

---

## 💡 HƯỚNG DẪN KIỂM TRA NHANH SAU MỖI LẦN CẬP NHẬT

```bash
# 1. Kiểm tra Backend và chạy Unit Test RecSys
cd backend
./gradlew test --tests RecommendationServiceTest

# 2. Kiểm tra AI Service và các thuật toán gợi ý
cd recsys
./venv/Scripts/python.exe -m uvicorn app.main:app --port 8000 --reload

# 3. Kiểm tra Frontend
cd frontend
npm run dev
```
*(Chi tiết thuật toán gợi ý xem tại `docs/CHI_TIET_THUAT_TOAN_RECSYS.md`)*
