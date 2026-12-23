# 📚 TÀI LIỆU TOÀN DIỆN VỀ THUẬT TOÁN HỆ THỐNG GỢI Ý (RECSYS SPECIFICATION)

> **Hệ thống:** BookRunner E-Commerce Recommendation Engine  
> **Kiến trúc:** Microservice kết hợp (Python FastAPI AI Engine + Spring Boot Serving Layer + MariaDB + Redis Cache)  
> **Phạm vi tài liệu:** Đặc tả kỹ thuật chuyên sâu và độc lập về các thuật toán gợi ý, mô hình toán học, luồng xử lý dữ liệu, lược đồ cơ sở dữ liệu và cơ chế tích hợp giữa các module.

---

## 📑 MỤC LỤC

1. [Tổng Quan & Thách Thức Nghiệp Vụ](#1-tổng-quan--thách-thức-nghiệp-vụ)
2. [Hệ Sinh Thái Thuật Toán Gợi Ý (Algorithm Landscape)](#2-hệ-sinh-thái-thuật-toán-gợi-ý-algorithm-landscape)
3. [Thuật Toán 1: Content-Based Filtering (CBF)](#3-thuật-toán-1-content-based-filtering-cbf)
4. [Thuật Toán 2: Item-Item Co-Purchase (Frequently Bought Together)](#4-thuật-toán-2-item-item-co-purchase-frequently-bought-together)
5. [Thuật Toán 3: Implicit Collaborative Filtering (ALS)](#5-thuật-toán-3-implicit-collaborative-filtering-als)
6. [Thuật Toán 4: Weighted Hybrid Recommender (Mô Hình Lai Ghép Động)](#6-thuật-toán-4-weighted-hybrid-recommender-mô-hình-lai-ghép-động)
7. [Cơ Chế Cold-Start Fallback (Mạng Lưới An Toàn)](#7-cơ-chế-cold-start-fallback-mạng-lưới-an-toàn)
8. [Đo Lường & Đánh Giá Chất Lượng Mô Hình (Offline Evaluation Metrics)](#8-đo-lường--đánh-giá-chất-lượng-mô-hình-offline-evaluation-metrics)
9. [Mô Hình Dữ Liệu & Tương Tác Cơ Sở Dữ Liệu (Database Interaction)](#9-mô-hình-dữ-liệu--tương-tác-cơ-sở-dữ-liệu-database-interaction)
10. [Tương Tác Liên Module Trong Toàn Bộ Hệ Thống](#10-tương-tác-liên-module-trong-toàn-bộ-hệ-thống)
11. [Bảng Tổng Hợp Siêu Tham Số (Hyperparameters Configuration)](#11-bảng-tổng-hợp-siêu-tham-số-hyperparameters-configuration)

---

## 1. TỔNG QUAN & THÁCH THỨC NGHIỆP VỤ

Trong một nền tảng bán sách trực tuyến với hàng ngàn đầu sách, khách hàng thường rơi vào trạng thái "ngộp thông tin" (Choice Overload). Hệ thống gợi ý (Recommender System - RecSys) đóng vai trò là một trợ lý thông minh hỗ trợ độc giả khám phá sách đúng gu, tối ưu tỷ lệ chuyển đổi (Conversion Rate) và giá trị đơn hàng (AOV).

Hệ thống được thiết kế để giải quyết 4 thách thức khoa học dữ liệu cốt lõi:

```
+-----------------------------------------------------------------------------------+
|                           CÁC THÁCH THỨC CỐT LÕI CỦA RECSYS                       |
+--------------------------+--------------------------------------------------------+
| 1. Data Sparsity         | Hơn 99.5% ô trong ma trận Người dùng - Sách là số 0.   |
|    (Độ thưa dữ liệu)     | Người dùng trung bình chỉ xem hoặc mua 3-10 cuốn sách. |
+--------------------------+--------------------------------------------------------+
| 2. Implicit Feedback     | Hành vi ngầm định (xem, thêm giỏ, mua) chiếm >95%,     |
|    (Phản hồi ngầm định)  | chỉ <5% người dùng chủ động chấm sao (rating tường minh)|
+--------------------------+--------------------------------------------------------+
| 3. Cold-Start Problem    | • User mới: Chưa có lịch sử tương tác nào.             |
|    (Khởi đầu lạnh)       | • Sách mới: Vừa nhập kho, chưa ai click hay đặt mua.   |
+--------------------------+--------------------------------------------------------+
| 4. Concept Drift         | Sở thích người dùng suy giảm theo thời gian. Cuốn sách |
|    (Time-Decay)          | xem 3 tháng trước không phản ánh nhu cầu hôm nay.      |
+--------------------------+--------------------------------------------------------+
```

---

## 2. HỆ SINH THÁI THUẬT TOÁN GỢI Ý (ALGORITHM LANDSCAPE)

Hệ thống kết hợp 4 thuật toán riêng biệt nhưng bổ trợ chặt chẽ cho nhau, tạo nên bức tranh gợi ý toàn diện tại từng điểm chạm khách hàng:

```
                            KIẾN TRÚC THUẬT TOÁN RECSYS
                            
      [Sách Active & Metadata]            [Lịch sử Tương tác]            [Đơn hàng & Giỏ hàng]
                 │                                  │                               │
                 ▼                                  ▼                               ▼
       ┌──────────────────┐               ┌──────────────────┐            ┌──────────────────┐
       │  Content-Based   │               │  Implicit ALS    │            │   Co-Purchase    │
       │ Filtering (CBF)  │               │ Matrix Factorize │            │   (Item-Item)    │
       └────────┬─────────┘               └────────┬─────────┘            └────────┬─────────┘
                │                                  │                               │
                │     ┌──────────────────────┐     │                               │
                └────►│   Weighted Hybrid    │◄────┘                               │
                      │ Recommender (α_i dyn)│                                     │
                      └──────────┬───────────┘                                     │
                                 │                                                 │
                                 ▼                                                 ▼
                      ┌──────────────────────┐                        ┌──────────────────────┐
                      │ user_recommendations │                        │  book_similarities   │
                      │ (Type: 'FOR_YOU')    │                        │ ('CONTENT_BASED' /   │
                      └──────────────────────┘                        │  'ALSO_BOUGHT')      │
                                                                      └──────────────────────┘
```

| Thuật toán | Mục tiêu nghiệp vụ | Điểm chạm UI | Input đầu vào | Output đích |
|:---|:---|:---|:---|:---|
| **Content-Based Filtering (CBF)** | Tìm sách có nội dung/thể loại/tác giả tương đồng | Tab "Sách tương tự" tại trang chi tiết sách | Metadata sách (Title, Author, Category, Description) | Bảng `book_similarities` (`similarity_type='CONTENT_BASED'`) |
| **Item-Item Co-Purchase (FBT)** | Khai phá mẫu mua kèm ("Thường được mua cùng") | Khối "Frequently Bought Together" & Giỏ hàng | Lịch sử đơn hàng `orders` & `order_items` | Bảng `book_similarities` (`similarity_type='ALSO_BOUGHT'`) |
| **Implicit ALS (Collaborative)** | Học ma trận tiềm ẩn người dùng - sản phẩm | Huấn luyện embedding cá nhân hóa | Tương tác ngầm định có trọng số thời gian (`user_book_interactions`) | Ma trận User & Item Factors |
| **Weighted Hybrid Recommender** | Kết hợp ALS + CBF với trọng số động chống Cold-Start | "Gợi ý dành riêng cho bạn" trên Trang chủ | Embedding ALS + Vector hồ sơ CBF + Tần suất item | Bảng `user_recommendations` (`recommendation_type='FOR_YOU'`) |
| **Cold-Start Fallback** | Dự phòng khi chưa có đủ dữ liệu cá nhân | Trang chủ (khách vãng lai) / Chi tiết sách mới | Điểm bán chạy (`sold_count`) + Rating (`average_rating`) | API Fallback trực tiếp |

---

## 3. THUẬT TOÁN 1: CONTENT-BASED FILTERING (CBF)

* **Tập tin hiện thực:** `app/algorithms/content_based.py`
* **Mục đích:** Đo lường độ tương đồng ngữ nghĩa giữa các cuốn sách dựa trên thông tin mô tả nội dung và phân loại. Giải quyết triệt để vấn đề Cold-Start cho sách mới nhập kho.

### 3.1. Xây Dựng Hồ Sơ Văn Bản (Weighted Document Representation)
Không phải trường dữ liệu nào cũng có giá trị phân loại như nhau. Hệ thống gán trọng số bằng cách nhân bản tần suất xuất hiện của các trường quan trọng:

$$\text{Document}_i = 2 \times \text{Title} + 2 \times \text{Author} + 3 \times \text{Category} + 1 \times \text{Description}$$

* **Title × 2:** Giúp nhận diện bộ sách hoặc các tựa sách có từ khóa cốt lõi trùng lặp.
* **Author × 2:** Tạo cụm tương đồng cao giữa các sách của cùng một tác giả.
* **Category × 3:** Thể loại là tiêu chí phân loại quan trọng nhất (ví dụ: Sách CNTT không nên gợi ý sách Nấu ăn).
* **Description × 1:** Bổ sung ngữ cảnh nhưng giữ trọng số 1 để tránh các từ chung làm nhiễu mô hình.

### 3.2. Tiền Xử Lý Văn Bản & TF-IDF Vectorizer
* **Vietnamese Stop-Words:** Loại bỏ 47 hư từ phổ biến tiếng Việt (`là`, `của`, `và`, `các`, `những`, `cuốn`, `sách`, `tác giả`, `nội dung`...).
* **N-gram Range:** $(1, 2)$ — Bắt được cả từ đơn và từ ghép có nghĩa trong tiếng Việt (ví dụ: `học máy`, `trí tuệ nhân tạo`, `kinh tế vi mô`).
* **Max Features:** $5000$ đặc trưng phân biệt nhất.
* **Sublinear TF Scaling:** Áp dụng công thức $\text{TF}_{\text{sublinear}} = 1 + \ln(\text{TF})$ thay vì tần suất thô nhằm hạn chế sự lấn át của các từ lặp lại quá nhiều lần trong phần mô tả dài.

$$\text{TF-IDF}(t, d, D) = (1 + \ln(\text{TF}(t, d))) \times \ln\left(\frac{1 + |D|}{1 + \text{DF}(t, D)}\right) + 1$$

### 3.3. Đo Lường Cosine Similarity
Sau khi có ma trận đặc trưng $V \in \mathbb{R}^{N \times 5000}$, độ tương đồng giữa sách $i$ và sách $j$ được tính bằng góc Cosine:

$$\text{CosineSimilarity}(v_i, v_j) = \frac{v_i \cdot v_j}{\|v_i\|_2 \times \|v_j\|_2} \in [0, 1]$$

### 3.4. Rút Trích Top-K & Lưu Trữ
1. Với mỗi cuốn sách $i$, lấy hàng thứ $i$ trong ma trận tương đồng.
2. Đặt điểm tự thân $\text{Sim}(i, i) = -1.0$ để loại bỏ chính nó.
3. Dùng `np.argsort` giảm dần để trích xuất $K = \text{settings.CBF\_TOP\_K}$ (mặc định $K=10$).
4. Chỉ giữ lại các cặp có $\text{Score} > 0.0$.
5. Xóa các bản ghi cũ của type `CONTENT_BASED` và `bulk_insert_mappings` vào bảng `book_similarities`.

---

## 4. THUẬT TOÁN 2: ITEM-ITEM CO-PURCHASE (FREQUENTLY BOUGHT TOGETHER)

* **Tập tin hiện thực:** `app/algorithms/co_purchase.py`
* **Mục đích:** Khai phá tri thức từ hành vi mua hàng thực tế của tập khách hàng. Hai cuốn sách dù nội dung khác nhau nhưng thường xuyên được đặt trong cùng một giỏ hàng sẽ được liên kết với nhau.

### 4.1. Lọc Dữ Liệu Đơn Hàng Hợp Lệ
* Truy vấn bảng `orders` JOIN `order_items` JOIN `books`.
* **Loại trừ đơn hàng không hợp lệ:** Loại bỏ hoàn toàn các đơn có trạng thái `CANCELLED` (đã hủy) hoặc `RETURNED` (đã trả hàng).
* **Điều kiện giỏ hàng:** Chỉ xử lý các đơn hàng có từ $2$ sản phẩm active trở lên ($|\text{Basket}| \ge 2$).

### 4.2. Đếm Tần Suất Đồng Xuất Hiện (Co-occurrence Matrix)
Với mỗi đơn hàng chứa danh sách sách $B = \{b_1, b_2, \dots, b_m\}$, hệ thống cập nhật:
* Số lần xuất hiện của từng sách: $\text{Count}(b) \leftarrow \text{Count}(b) + 1$
* Số lần xuất hiện của cặp sách không thứ tự $(a, b)$ với $a < b$: $\text{PairCount}(a, b) \leftarrow \text{PairCount}(a, b) + 1$.

### 4.3. Chuẩn Hóa Điểm Liên Kết Bằng Cosine-Normalized Co-occurrence
Nếu chỉ dùng tần suất thô $\text{PairCount}(a, b)$, các cuốn sách "Best Seller" (ví dụ: Đắc Nhân Tâm) sẽ luôn xuất hiện trong gợi ý của mọi cuốn sách khác chỉ vì nó được mua quá nhiều. Để loại bỏ hiện tượng thiên vị sách bán chạy, thuật toán áp dụng Cosine Normalization:

$$\text{Score}(a, b) = \frac{\text{PairCount}(a, b)}{\sqrt{\text{OrderCount}(a) \times \text{OrderCount}(b)}}$$

* **Lọc nhiễu:** Cặp sách phải thỏa mãn $\text{PairCount}(a, b) \ge \text{settings.CO\_PURCHASE\_MIN\_COUNT}$ (mặc định $\ge 1$).

### 4.4. Trích Xuất Hai Chiều & Lưu Trữ
* Mối quan hệ Co-Purchase được xây dựng **2 chiều đối xứng**:
  * Khi xem sách $A \rightarrow$ gợi ý Top-K sách $B$ mua kèm.
  * Khi xem sách $B \rightarrow$ gợi ý Top-K sách $A$ mua kèm.
* Lấy Top-$K = \text{settings.CO\_PURCHASE\_TOP\_K}$ (mặc định $K=10$), lưu vào `book_similarities` với `similarity_type = 'ALSO_BOUGHT'`.

---

## 5. THUẬT TOÁN 3: IMPLICIT COLLABORATIVE FILTERING (ALS)

* **Tập tin hiện thực:** `app/algorithms/als_recommender.py`
* **Mục đích:** Phân tích hành vi tiêu dùng ngầm định trong quá khứ của người dùng để học các vector tiềm ẩn (latent vectors), từ đó dự đoán mức độ ưa thích của người dùng đối với các đầu sách họ chưa từng tiếp cận.

### 5.1. Mô Hình Hóa Trọng Số Tương Tác Gốc (Base Weight)
Bảng `user_book_interactions` ghi nhận các hành động ngầm định với trọng số mặc định tăng dần theo mức độ đầu tư tâm lý:

| Hành động (`interaction_type`) | Trọng số gốc ($w_{\text{base}}$) | Ý nghĩa hành vi |
|:---|:---:|:---|
| `VIEW` | $1.0$ | Lướt xem trang chi tiết sách |
| `ADD_TO_CART` | $3.0$ | Có ý định mua hàng cao |
| `BUY` | $5.0$ | Đã thanh toán thành công |
| `RATING` | $1.0 \rightarrow 5.0$ | Số sao thực tế do người dùng đánh giá |

### 5.2. Hàm Suy Giảm Thời Gian (Exponential Time-Decay)
Sở thích người dùng có tính trôi dạt (Concept Drift). Tương tác xảy ra gần đây phải có trọng số cao hơn tương tác trong quá khứ:

$$w(e) = w_{\text{base}} \times \exp(-\lambda \times \Delta t)$$

* $\Delta t$: Khoảng thời gian tính bằng ngày kể từ khi xảy ra tương tác đến thời điểm hiện tại: $\Delta t = \frac{t_{\text{now}} - t_{\text{event}}}{86400}$.
* $\lambda = 0.05$ (`settings.TIME_DECAY_LAMBDA`): Hệ số suy giảm.
  * Ngày thứ $0$: $w = w_{\text{base}} \times 1.0$ (nguyên giá trị).
  * Ngày thứ $14$ (chu kỳ bán rã): $w \approx w_{\text{base}} \times e^{-0.70} \approx 0.5 \times w_{\text{base}}$ (giảm 50%).
  * Ngày thứ $60$: $w \approx w_{\text{base}} \times e^{-3.0} \approx 0.05 \times w_{\text{base}}$ (giảm 95%).

### 5.3. Bão Hòa Tương Tác (Logarithmic Saturation)
Nếu một người dùng liên tục click xem lại một cuốn sách 100 lần trong 1 tuần (hoặc bot cào dữ liệu), tổng trọng số không được phép tăng tuyến tính gây lệch ma trận. Hệ thống áp dụng Log Saturation:

$$R_{ui} = 1 + \ln\left(1 + \sum_{e \in E_{ui}} w(e)\right) = 1 + \text{log1p}\left(\sum w(e)\right)$$

### 5.4. Xây Dựng Ma Trận Thưa (Scipy CSR Sparse Matrix)
* Ánh xạ `user_id \rightarrow row_idx` và `book_id \rightarrow col_idx`.
* Chuyển đổi thành ma trận thưa nén hàng `scipy.sparse.csr_matrix` kiểu `float32`.
* Tiết kiệm bộ nhớ RAM tuyệt đối khi tỷ lệ thưa (Sparsity) thường vượt quá $99\%$.

### 5.5. Tối Ưu Hóa Hàm Mục Tiêu Implicit ALS (Hu-Koren-Volinsky)
Mô hình implicit ALS coi mọi cặp $(u, i)$ đều có thông tin:
* Mức độ ưu tiên nhị phân: $p_{ui} = 1$ nếu $R_{ui} > 0$, ngược lại $p_{ui} = 0$.
* Ma trận độ tin cậy (Confidence Matrix): $c_{ui} = 1 + \alpha R_{ui}$ với $\alpha = 40.0$ (`settings.ALS_ALPHA`).

Hàm mục tiêu cần tối thiểu hóa:

$$\mathcal{L}_{\text{ALS}} = \sum_{u, i} c_{ui} \left( p_{ui} - x_u^T y_i \right)^2 + \lambda_{\text{reg}} \left( \sum_u \|x_u\|_2^2 + \sum_i \|y_i\|_2^2 \right)$$

* $x_u \in \mathbb{R}^K$: Vector tiềm ẩn của User $u$ ($K = 32$ factors).
* $y_i \in \mathbb{R}^K$: Vector tiềm ẩn của Sách $i$ ($K = 32$ factors).
* $\lambda_{\text{reg}} = 0.1$: Hệ số chính quy hóa chống Overfitting.
* Thuật toán luân phiên cố định $X$ để giải nghiệm đóng cho $Y$, sau đó cố định $Y$ giải cho $X$ qua 15 vòng lặp (`iterations=15`).

### 5.6. Dự Đoán Điểm & Hậu Xử Lý Nghiệp Vụ
1. Gọi `model.recommend(userid=u, user_items=matrix[u], N=n_fetch)`.
2. **Loại bỏ sách đã mua (BUY Filter):** Người dùng đã mua cuốn sách đó rồi thì không gợi ý lại trong mục khám phá.
3. **Loại bỏ sách ngừng kinh doanh:** Kiểm tra cờ `active == True` trong bảng `books`.
4. **Loại trừ User ảo:** Chỉ ghi gợi ý cho `real_user_ids` (người dùng thật đăng ký tài khoản).
5. Trích xuất Top-20 (`ALS_TOP_K`), lưu vào bảng `user_recommendations`.

---

## 6. THUẬT TOÁN 4: WEIGHTED HYBRID RECOMMENDER (MÔ HÌNH LAI GHÉP ĐỘNG)

* **Tập tin hiện thực:** `app/algorithms/hybrid.py`
* **Mục đích:** Khắc phục nhược điểm chí mạng của ALS thuần túy (không thể gợi ý sách mới do sách mới chưa có tương tác để tạo vector $y_i$). Mô hình kết hợp đồng thời ALS và Content-Based với cơ chế **Dynamic Item Confidence Weighting**.

```
                           SƠ ĐỒ CƠ CHẾ LAI GHÉP ĐỘNG
                           
        [Lịch sử User (Decayed)]                   [Active Books]
                   │                                      │
                   ├──────────────────┐                   │
                   ▼                  ▼                   ▼
           [ALS User Factor]   [User Profile]     [TF-IDF Vectors]
                   │           (Vector sở thích)          │
                   ▼                  │                   │
             [ALS Scores]             └─────────┬─────────┘
          (Min-Max Normalized)                  ▼
                   │                       [CBF Scores]
                   │                    (Cosine Similarity)
                   ▼                            ▼
              Score_ALS                    Score_CBF
                   │                            │
                   └───► [Trọng số động α_i] ◄──┘
                                 │
                                 ▼
                     Score_Hybrid = α_i * Score_ALS + (1 - α_i) * Score_CBF
                                 │
                                 ▼
                         Top-20 Gợi Ý Tối Ưu
```

### 6.1. Xây Dựng Vector Hồ Sơ Sở Thích Người Dùng (User Profile Vector)
Dựa vào lịch sử tương tác có trọng số suy giảm thời gian $w_b$ của người dùng $u$, vector sở thích của họ trong không gian TF-IDF được tổng hợp:

$$p_u = \sum_{b \in H_u} w_b \times v_b$$

Chuẩn hóa vector về độ dài đơn vị (L2-norm):

$$\hat{p}_u = \frac{p_u}{\|p_u\|_2}$$

Điểm tương đồng nội dung của user $u$ với mọi cuốn sách active $i$:

$$\text{Score}_{\text{CBF}}(u, i) = \hat{p}_u \cdot v_i \in [0, 1]$$

### 6.2. Tính & Chuẩn Hóa Điểm ALS
Tích vô hướng giữa embedding user và item: $\text{RawScore}_{\text{ALS}}(u, i) = x_u^T y_i$.  
Vì điểm ALS thô có thể nằm ngoài khoảng $[0, 1]$, hệ thống áp dụng Min-Max Normalization:

$$\text{NormScore}_{\text{ALS}}(u, i) = \frac{\text{RawScore}_{\text{ALS}}(u, i) - \min(\text{ALS})}{\max(\text{ALS}) - \min(\text{ALS})}$$

*(Nếu sách mới chưa có trong ma trận ALS, điểm $\text{NormScore}_{\text{ALS}} = 0.0$)*.

### 6.3. Cơ Chế Trọng Số Động Phụ Thuộc Độ Trưởng Thành Của Sách (Dynamic Item Confidence)
Đây là hạt nhân sáng tạo giải quyết Item Cold-Start. Trọng số kết hợp $\alpha_i$ không cố định mà thay đổi theo số lượng tương tác thực tế của cuốn sách đó:

$$\gamma_i = \min\left(1.0, \frac{\text{TotalInteractions}(i)}{\text{ITEM\_COLD\_START\_THRESHOLD}}\right)$$

$$\alpha_i = \alpha_{\text{base}} \times \gamma_i$$

Với $\alpha_{\text{base}} = 0.65$ (`settings.HYBRID_ALPHA`) và $\text{ITEM\_COLD\_START\_THRESHOLD} = 5$:
* **Trường hợp 1 — Sách mới nhập kho ($\text{Interactions} = 0$):**  
  $\gamma_i = 0.0 \implies \alpha_i = 0.0$.  
  $$\text{Score}_{\text{Hybrid}}(u, i) = 1.0 \times \text{Score}_{\text{CBF}}(u, i)$$  
  $\rightarrow$ Cuốn sách mới được gợi ý cho độc giả hoàn toàn dựa trên sự tương đồng nội dung với gu đọc của họ!
* **Trường hợp 2 — Sách đang tích lũy ($\text{Interactions} = 2$):**  
  $\gamma_i = 2/5 = 0.4 \implies \alpha_i = 0.65 \times 0.4 = 0.26$.  
  $\rightarrow$ Mô hình tin tưởng $26\%$ vào ALS và $74\%$ vào Content-Based.
* **Trường hợp 3 — Sách đã trưởng thành ($\text{Interactions} \ge 5$):**  
  $\gamma_i = 1.0 \implies \alpha_i = 0.65$.  
  $$\text{Score}_{\text{Hybrid}}(u, i) = 0.65 \times \text{NormScore}_{\text{ALS}}(u, i) + 0.35 \times \text{Score}_{\text{CBF}}(u, i)$$  
  $\rightarrow$ Mô hình tận dụng tối đa sức mạnh Collaborative Filtering cá nhân hóa cao.

### 6.4. Ghi Đè Phục Vụ
Ghi Top-$20$ cuốn sách đạt điểm lai ghép cao nhất vào bảng `user_recommendations` với:
* `recommendation_type = 'FOR_YOU'`
* `algorithm = 'HYBRID'`

---

## 7. CƠ CHẾ COLD-START FALLBACK (MẠNG LƯỚI AN TOÀN)

Khi hệ thống gặp các trường hợp ngoại biên (Edge cases) mà mô hình máy học không thể xử lý, cơ chế dự phòng (Fallback) tự động kích hoạt tại tầng phục vụ:

```
+-----------------------------------------------------------------------------------+
|                        CHIẾN LƯỢC XỬ LÝ COLD-START & FALLBACK                     |
+-------------------+---------------------------------------------------------------+
| Đối tượng         | Giải pháp xử lý                                               |
+-------------------+---------------------------------------------------------------+
| User mới          | Nếu tương tác < userColdStartThreshold (mặc định < 3):        |
| (Cold-Start User) | Tự động trả về danh sách Trending (Bán chạy + Đánh giá cao).   |
+-------------------+---------------------------------------------------------------+
| Khách vãng lai    | Không có token đăng nhập: Gọi getTrending():                  |
| (Guest User)      | Lọc sách active, sort theo sold_count DESC, average_rating ≥4|
+-------------------+---------------------------------------------------------------+
| Sách mới chưa     | Nếu bảng book_similarities chưa có cặp tương đồng CBF:        |
| tính tương đồng   | Fallback truy vấn các sách cùng danh mục (Category Fallback). |
+-------------------+---------------------------------------------------------------+
```

---

## 8. ĐO LƯỜNG & ĐÁNH GIÁ CHẤT LƯỢNG MÔ HÌNH (OFFLINE EVALUATION METRICS)

* **Tập tin hiện thực:** `app/algorithms/evaluation.py`
* **API Endpoint:** `GET /api/recsys/evaluate?top_k=10`
* **Mục đích:** Cung cấp chỉ số khoa học để kiểm tra độ chính xác và chất lượng của mô hình định kỳ trước và sau khi huấn luyện lại.

### 8.1. Chiến Lược Phân Tách Tập Kiểm Thử (Temporal Hold-out Split)
Với mỗi người dùng có $\ge 3$ tương tác:
* **Train Set:** $75\%$ tương tác đầu tiên theo trục thời gian.
* **Test Set (Ground Truth):** $25\%$ tương tác gần đây nhất. Những cuốn sách trong tập này là đối tượng người dùng thực sự muốn tương tác trong tương lai.

### 8.2. Các Chỉ Số Đánh Giá Chuẩn Khoa Học Dữ Liệu

#### 1. Precision@K (Độ chuẩn xác tại Top-K)
Tỷ lệ các sách được gợi ý mà người dùng thực sự quan tâm trong tập kiểm thử:

$$\text{Precision@K} = \frac{|\text{Top-K Gợi ý} \cap \text{Sách Test}|}{K}$$

#### 2. Recall@K (Độ bao phủ mục tiêu tại Top-K)
Tỷ lệ các sách người dùng thích được hệ thống tìm ra thành công trong Top-K:

$$\text{Recall@K} = \frac{|\text{Top-K Gợi ý} \cap \text{Sách Test}|}{|\text{Sách Test}|}$$

#### 3. NDCG@K (Normalized Discounted Cumulative Gain)
Đánh giá chất lượng của thứ tự xếp hạng. Một gợi ý đúng nằm ở vị trí số 1 phải có giá trị cao hơn vị trí số 10:

$$\text{DCG@K} = \sum_{i=1}^K \frac{\text{rel}_i}{\log_2(i + 1)}$$

$$\text{IDCG@K} = \sum_{i=1}^{|\text{Hits}|} \frac{1}{\log_2(i + 1)}$$

$$\text{NDCG@K} = \frac{\text{DCG@K}}{\text{IDCG@K}} \in [0.0, 1.0]$$

*(với $\text{rel}_i = 1$ nếu item ở thứ hạng $i$ thuộc tập Test, ngược lại $\text{rel}_i = 0$)*.

#### 4. Catalog Coverage (Độ phủ danh mục)
Đo lường tỷ lệ các cuốn sách khác nhau trong kho được hệ thống đưa vào danh sách gợi ý:

$$\text{Catalog Coverage} = \frac{|\text{Distinct Recommended Books}|}{|\text{Total Active Books}|} \times 100\%$$

Chỉ số Coverage cao chứng minh mô hình không bị "kẹt" trong việc chỉ gợi ý một vài cuốn sách phổ thông nổi tiếng mà biết khai thác các cuốn sách ngách (Long Tail).

---

## 9. MÔ HÌNH DỮ LIỆU & TƯƠNG TÁC CƠ SỞ DỮ LIỆU (DATABASE INTERACTION)

Hệ thống gợi ý tương tác với 6 bảng trong cơ sở dữ liệu quan hệ MariaDB:

```
                            LƯỢC ĐỒ QUAN HỆ BẢNG RECSYS
                            
    ┌────────────────────────┐                   ┌────────────────────────┐
    │         users          │                   │         books          │
    ├────────────────────────┤                   ├────────────────────────┤
    │ id (PK)                │                   │ id (PK)                │
    │ email, full_name...    │                   │ title, author, desc    │
    └───────────┬────────────┘                   │ active, sold_count...  │
                │                                └───────────┬────────────┘
                │                                            │
                ├──────────────────────┬─────────────────────┤
                ▼                      ▼                     ▼
    ┌────────────────────────┐ ┌────────────────┐ ┌──────────────────────┐
    │user_book_interactions  │ │     orders     │ │  book_similarities   │
    ├────────────────────────┤ ├────────────────┤ ├──────────────────────┤
    │ id (PK)                │ │ id (PK)        │ │ book_id_1 (PK)       │
    │ user_id (FK/Index)     │ │ status...      │ │ book_id_2 (PK)       │
    │ book_id (FK/Index)     │ └───────┬────────┘ │ similarity_type (PK) │
    │ interaction_type       │         ▼          │ score                │
    │ weight, created_at     │ ┌────────────────┐ │ rank_order           │
    └────────────────────────┘ │  order_items   │ │ updated_at           │
                │              ├────────────────┤ └──────────────────────┘
                │              │ id (PK)        │
                │              │ order_id (FK)  │
                │              │ book_id (FK)   │
                ▼              └────────────────┘
    ┌────────────────────────┐
    │  user_recommendations  │
    ├────────────────────────┤
    │ user_id (PK)           │
    │ book_id (PK)           │
    │ recommendation_type(PK)│
    │ algorithm              │
    │ score, rank_order      │
    │ updated_at             │
    └────────────────────────┘
```

### 9.1. Chi Tiết Các Bảng Đích Lưu Kết Quả Huấn Luyện

#### Bảng `book_similarities` (Lưu kết quả CBF & Co-Purchase)
* **Khóa chính hỗn hợp (Composite PK):** `(book_id_1, book_id_2, similarity_type)`
* **Ý nghĩa các trường:**
  * `book_id_1`: Sách gốc (sách đang xem trên màn hình).
  * `book_id_2`: Sách được gợi ý.
  * `similarity_type`: 
    * `'CONTENT_BASED'`: Do thuật toán TF-IDF sinh ra.
    * `'ALSO_BOUGHT'`: Do thuật toán Co-Purchase FBT sinh ra.
  * `score`: Điểm tương đồng $[0.0, 1.0]$.
  * `rank_order`: Thứ tự xếp hạng ($1 \rightarrow K$).

#### Bảng `user_recommendations` (Lưu kết quả ALS & Hybrid)
* **Khóa chính hỗn hợp (Composite PK):** `(user_id, book_id, recommendation_type)`
* **Ý nghĩa các trường:**
  * `user_id`: Người dùng nhận gợi ý.
  * `book_id`: Sách được cá nhân hóa đề xuất.
  * `recommendation_type`: Khớp enum Java (`'FOR_YOU'`, `'DAILY_DISCOVER'`).
  * `algorithm`: Thuật toán sinh kết quả (`'ALS'`, `'HYBRID'`).
  * `score`: Điểm dự đoán sở thích.
  * `rank_order`: Thứ tự hiển thị ($1 \rightarrow K$).

### 9.2. Chiến Lược Ghi Dữ Liệu Lớn (Batch Writing Strategy)
* Không dùng `UPSERT` / `ON DUPLICATE KEY UPDATE` vì SQLAlchemy xử lý trên Composite PK không tối ưu.
* **Quy trình chuẩn hóa:**
  1. `DELETE` toàn bộ bản ghi theo `similarity_type` hoặc `recommendation_type` tương ứng.
  2. Sử dụng `db.bulk_insert_mappings(ModelClass, records)` để đẩy hàng ngàn bản ghi vào DB trong một single database roundtrip.
  3. Gọi `db.commit()` để hoàn tất transaction (hoặc `db.rollback()` nếu xảy ra ngoại lệ).

---

## 10. TƯƠNG TÁC LIÊN MODULE TRONG TOÀN BỘ HỆ THỐNG

Hệ thống được thiết kế theo mô hình bất đối xứng (Asymmetric Microservice Architecture) nhằm đảm bảo **tốc độ phản hồi UI cực nhanh** và **tính độc lập dịch vụ hoàn hảo**:

```
                                  KIẾN TRÚC TỔNG THỂ HỆ THỐNG
                                  
  ┌────────────────────────────────────────────────────────────────────────────────┐
  │                            CLIENT LAYER (React Vite)                           │
  └───────────────────┬────────────────────────────────────────┬───────────────────┘
                      │ GET /recommendations/...               │ POST /interactions/log
                      ▼                                        ▼
  ┌──────────────────────────────────────────────┐ ┌───────────────────────────────┐
  │         SERVING & SERVICING (Spring Boot)     │ │ INTERACTION PIPELINE (Spring) │
  │ • Check Redis Cache                          │ │ • Rate Limiting (60 req/min)  │
  │ • Fallback DB & RAM Cache                    │ │ • Debounce (VIEW 15m, CART 2m)│
  │ • Xử lý Cold-Start Business Rules            │ │ • Async Worker ThreadPool     │
  └──────────────────────┬───────────────────────┘ └───────────────┬───────────────┘
                         │                                         │
                         ▼                                         ▼
  ┌────────────────────────────────────────────────────────────────────────────────┐
  │                            DATABASE (MariaDB 11)                               │
  │   books | categories | orders | order_items | interactions | recommendations    │
  └────────────────────────────────────────────────────────────────────────────────┘
                         ▲                                         ▲
                         │ Đọc dữ liệu                             │ Ghi kết quả
                         └───────────────────┬─────────────────────┘
                                             │
  ┌──────────────────────────────────────────┴─────────────────────────────────────┐
  │                    FASTAPI RECSYS MICROSERVICE (TT_Goi_y)                      │
  │  Pipeline: CBF ──► Co-Purchase ──► ALS ──► Weighted Hybrid ──► Evaluate        │
  │  Kích hoạt bởi:                                                                │
  │    1. Cron Job: 02:00 AM mỗi ngày (RecSysScheduledTrainer)                     │
  │    2. Admin Trigger: Nút "Huấn luyện lại" trên trang Quản trị                 │
  └────────────────────────────────────────────────────────────────────────────────┘
```

### 10.1. Điểm Tách Rời Trọng Yếu (Zero-Runtime-Dependency)
* **Tầng phục vụ người dùng (Serving Layer):** Do Spring Boot đảm nhiệm. Khi người dùng vào trang chủ hoặc xem chi tiết sách, Spring Boot truy vấn trực tiếp từ **Redis Cache** hoặc bảng `user_recommendations` / `book_similarities` trong MariaDB.
* **Thời gian thực:** Spring Boot **không gọi** sang FastAPI khi phục vụ request của khách hàng. Do đó, nếu FastAPI offline hoặc đang bận huấn luyện dữ liệu lớn, người dùng cuối hoàn toàn không bị ảnh hưởng (Zero Latency Overhead & High Availability).

### 10.2. Luồng Tracking Hành Vi Bất Đồng Bộ
1. Người dùng click xem sách trên React Frontend.
2. React gửi payload tới `POST /api/v1/interactions/log` của Spring Boot.
3. `InteractionServiceImpl` kiểm tra Rate Limit (tối đa 60 requests/phút).
4. Kiểm tra **Atomic Debounce** trong RAM:
   * Sự kiện `VIEW`: Bỏ qua nếu cùng User-Book đã log trong vòng 15 phút.
   * Sự kiện `ADD_TO_CART`: Bỏ qua nếu đã log trong vòng 2 phút.
5. Đẩy tác vụ vào ThreadPool `@Async("interactionTaskExecutor")` ghi vào bảng `user_book_interactions`.

### 10.3. Cơ Chế Huấn Luyện Định Kỳ & Xóa Cache
1. Đúng **02:00 AM hàng ngày**, `RecSysScheduledTrainer` trong Spring Boot kích hoạt cron job:
   ```java
   @Scheduled(cron = "${app.recsys.training-cron:0 0 2 * * ?}")
   public void scheduledRetrain() {
       recSysAdminService.train("all");
   }
   ```
2. Spring Boot gửi request `POST /api/recsys/train/all` sang FastAPI.
3. FastAPI thực thi tuần tự 4 thuật toán: `CBF` $\rightarrow$ `Co-Purchase` $\rightarrow$ `ALS` $\rightarrow$ `Hybrid`.
4. Khi FastAPI phản hồi thành công, `RecSysAdminServiceImpl` trong Spring Boot thực hiện **Evict toàn bộ 4 Cache**:
   * `CacheNames.FOR_YOU`
   * `CacheNames.RELATED`
   * `CacheNames.FBT`
   * `CacheNames.TRENDING`
5. Lần truy cập tiếp theo của người dùng sẽ nhận ngay các kết quả gợi ý mới nhất.

---

## 11. BẢNG TỔNG HỢP SIÊU THAM SỐ (HYPERPARAMETERS CONFIGURATION)

Toàn bộ các siêu tham số của hệ thống được quản lý tập trung tại `app/config.py` và có thể tùy biến qua file môi trường `.env`:

| Siêu tham số | Giá trị mặc định | Giải thích ý nghĩa kỹ thuật |
|:---|:---:|:---|
| `CBF_TOP_K` | `10` | Số lượng sách tương tự theo nội dung tối đa lưu cho mỗi đầu sách |
| `CBF_MAX_FEATURES` | `5000` | Số lượng từ khóa đặc trưng tối đa trong từ điển TF-IDF |
| `ALS_FACTORS` | `32` | Số chiều tiềm ẩn $K$ của vector User và Item trong không gian ALS |
| `ALS_ITERATIONS` | `15` | Số vòng lặp tối ưu luân phiên Least Squares |
| `ALS_REGULARIZATION` | `0.1` | Hệ số chính quy hóa $\lambda_{\text{reg}}$ chống hiện tượng Overfitting |
| `ALS_ALPHA` | `40.0` | Hệ số tỷ lệ độ tin cậy $c_{ui} = 1 + \alpha R_{ui}$ cho phản hồi ngầm định |
| `ALS_TOP_K` | `20` | Số lượng gợi ý cá nhân hóa tối đa lưu cho mỗi người dùng |
| `CO_PURCHASE_TOP_K` | `10` | Số lượng sách "mua cùng" tối đa cho mỗi đầu sách |
| `CO_PURCHASE_MIN_COUNT`| `1` | Số đơn hàng tối thiểu cùng chứa cặp sách để được coi là hợp lệ |
| `HYBRID_ALPHA` | `0.65` | Trọng số ưu tiên Collaborative Filtering (phần còn lại $0.35$ cho CBF) |
| `HYBRID_TOP_K` | `20` | Số lượng gợi ý lai ghép tối đa ghi vào bảng `user_recommendations` |
| `ITEM_COLD_START_THRESHOLD` | `5` | Ngưỡng số lượng tương tác để một cuốn sách được coi là "trưởng thành" |
| `TIME_DECAY_LAMBDA` | `0.05` | Hệ số suy giảm sở thích theo thời gian (chu kỳ bán rã $\approx 14$ ngày) |
| `VIEW_DEBOUNCE_TTL` | `15 phút` | Thời gian chống spam ghi nhận sự kiện xem sách trùng lặp |
| `CART_DEBOUNCE_TTL` | `2 phút` | Thời gian chống spam ghi nhận sự kiện thêm giỏ hàng trùng lặp |

---
*Tài liệu kỹ thuật được thiết kế chuẩn mực độc lập cho phân hệ thuật toán gợi ý của BookRunner. Mọi thay đổi logic toán học cần được cập nhật đồng bộ vào tài liệu này.*
