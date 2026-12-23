# 📚 BÁO CÁO KHOA HỌC & ĐẶC TẢ CHI TIẾT CÁC THUẬT TOÁN HỆ THỐNG GỢI Ý (RECSYS)
**Dự án:** Nền tảng thương mại điện tử bán sách trực tuyến BookRunner  
**Kiến trúc:** Microservice kết hợp (Python FastAPI AI Engine + Spring Boot Serving Layer + MariaDB + Redis Cache)  
**Phiên bản tài liệu:** 2.0 - Production Specification

---

## 📑 MỤC LỤC
1. [Tổng quan & 4 Thách thức Khoa học Dữ liệu](#1-tổng-quan--4-thách-thức-khoa-học-dữ-liệu)
2. [Bản đồ Kiến trúc Thuật toán (Algorithm Landscape)](#2-bản-đồ-kiến-trúc-thuật-toán-algorithm-landscape)
3. [Thuật toán 1: Content-Based Filtering (CBF)](#3-thuật-toán-1-content-based-filtering-cbf)
   - 3.1. Xây dựng Hồ sơ văn bản có trọng số (Weighted Document)
   - 3.2. Tiền xử lý văn bản & TF-IDF Vectorizer
   - 3.3. Đo lường Cosine Similarity
   - 3.4. Bảng tham số & Cơ sở lựa chọn
4. [Thuật toán 2: Item-Item Co-Purchase (Frequently Bought Together)](#4-thuật-toán-2-item-item-co-purchase-frequently-bought-together)
   - 4.1. Lọc đơn hàng hợp lệ & Đếm tần suất
   - 4.2. Vấn đề Best-Seller Bias & Chuẩn hóa Cosine Co-occurrence
   - 4.3. Bảng tham số & Cơ sở lựa chọn
5. [Thuật toán 3: Implicit Collaborative Filtering (ALS)](#5-thuật-toán-3-implicit-collaborative-filtering-als)
   - 5.1. Mô hình hóa trọng số tương tác gốc (Base Weight)
   - 5.2. Hàm suy giảm thời gian (Exponential Time-Decay)
   - 5.3. Bão hòa tương tác (Logarithmic Saturation)
   - 5.4. Hàm mục tiêu tối ưu hóa Implicit ALS (Hu-Koren-Volinsky)
   - 5.5. Cơ chế giải nghiệm đóng Alternating Least Squares
   - 5.6. Bảng tham số & Cơ sở lựa chọn
6. [Thuật toán 4: Weighted Hybrid Recommender (Mô hình Lai ghép Động)](#6-thuật-toán-4-weighted-hybrid-recommender-mô-hình-lai-ghép-động)
   - 6.1. Xây dựng Vector Hồ sơ sở thích người dùng (User Profile Vector)
   - 6.2. Chuẩn hóa điểm ALS (Min-Max Normalization)
   - 6.3. Trọng số động theo độ trưởng thành của sách (Dynamic Item Confidence)
   - 6.4. Phân tích 3 kịch bản thực tế & Triệt tiêu Item Cold-Start
7. [Mạng lưới an toàn Cold-Start Fallback](#7-mạng-lưới-an-toàn-cold-start-fallback)
8. [Đo lường & Đánh giá chất lượng mô hình (Offline Evaluation Metrics)](#8-đo-lường--đánh-giá-chất-lượng-mô-hình-offline-evaluation-metrics)
   - 8.1. Phân tách tập dữ liệu kiểm thử (Temporal Hold-out Split)
   - 8.2. Precision@K & Recall@K
   - 8.3. NDCG@K (Normalized Discounted Cumulative Gain)
   - 8.4. Catalog Coverage (%)
9. [Bảng tổng hợp toàn bộ siêu tham số hệ thống (Hyperparameters)](#9-bảng-tổng-hợp-toàn-bộ-siêu-tham-số-hệ-thống-hyperparameters)

---

## 1. TỔNG QUAN & 4 THÁCH THỨC KHOA HỌC DỮ LIỆU

Trong một nền tảng thương mại điện tử bán sách với hàng ngàn đầu sách, khách hàng thường rơi vào trạng thái "ngộp thông tin" (*Choice Overload*). Hệ thống gợi ý (RecSys) đóng vai trò là một trợ lý thông minh hỗ trợ độc giả khám phá sách đúng gu, tối ưu tỷ lệ chuyển đổi (Conversion Rate) và giá trị trung bình trên mỗi đơn hàng (Average Order Value - AOV).

Mô hình toán học của BookRunner được thiết kế nhằm giải quyết triệt để 4 thách thức cốt lõi:

```
+-----------------------------------------------------------------------------------+
|                           4 THÁCH THỨC CỐT LÕI CỦA RECSYS                         |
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

## 2. BẢN ĐỒ KIẾN TRÚC THUẬT TOÁN (ALGORITHM LANDSCAPE)

Hệ thống kết hợp 4 thuật toán riêng biệt nhưng bổ trợ chặt chẽ cho nhau, tạo nên bức tranh gợi ý đa điểm chạm trên giao diện người dùng:

```
                             BẢN ĐỒ KIẾN TRÚC THUẬT TOÁN RECSYS
                             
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

| Thuật toán | Điểm chạm UI | Input đầu vào | Output đích |
|:---|:---|:---|:---|
| **Content-Based Filtering (CBF)** | Tab "Sách tương tự" tại trang chi tiết sách | Metadata sách (Title, Author, Category, Description) | Bảng `book_similarities` (`CONTENT_BASED`) |
| **Item-Item Co-Purchase (FBT)** | Khối "Frequently Bought Together" & Giỏ hàng | Lịch sử đơn hàng `orders` & `order_items` | Bảng `book_similarities` (`ALSO_BOUGHT`) |
| **Implicit ALS (Collaborative)** | Huấn luyện embedding người dùng & sách | Tương tác ngầm định có trọng số thời gian | Ma trận User & Item Latent Factors |
| **Weighted Hybrid Recommender** | "Gợi ý dành riêng cho bạn" trên Trang chủ | Embedding ALS + Vector sở thích CBF + Tần suất sách | Bảng `user_recommendations` (`FOR_YOU`) |
| **Cold-Start Fallback** | Trang chủ khách mới / Chi tiết sách chưa train | Doanh số (`sold_count`) + Rating (`average_rating`) | API Fallback phục vụ tức thì |

---

## 3. THUẬT TOÁN 1: CONTENT-BASED FILTERING (CBF)
* **Tập tin nguồn:** `app/algorithms/content_based.py`
* **Mục tiêu:** Đo lường độ tương đồng ngữ nghĩa giữa các cuốn sách dựa trên thông tin mô tả và phân loại. Giải quyết triệt để vấn đề Cold-Start cho sách mới nhập kho.

### 3.1. Xây dựng Hồ sơ văn bản có trọng số (Weighted Document)
Không phải trường dữ liệu nào cũng có giá trị phân loại như nhau. Thuật toán gán trọng số bằng cách nhân bản tần suất các trường khóa:

$$\text{Document}_i = (2 \times \text{Title}) + (2 \times \text{Author}) + (3 \times \text{Category}) + (1 \times \text{Description})$$

#### Giải thích chi tiết & Tại sao có công thức này:
1. **$\text{Title} \times 2$:** Tiêu đề thường chứa các từ khóa định danh tập sách hoặc chủ đề cốt lõi (ví dụ: *"Nhà Giả Kim"*, *"Clean Code"*). Lặp 2 lần giúp các từ này nổi bật trong không gian vector.
2. **$\text{Author} \times 2$:** Độc giả thường có xu hướng đọc nhiều sách của cùng một tác giả (ví dụ: *Nguyễn Nhật Ánh*, *Haruki Murakami*). Trọng số 2 tạo lực hút cụm (cluster) giữa các tác phẩm cùng tác giả.
3. **$\text{Category} \times 3$:** Thể loại là **đặc trưng cốt lõi nhất** để gom nhóm sách. Một cuốn sách Công nghệ thông tin không thể được gợi ý sang Sách nấu ăn chỉ vì có vài từ chung trong mô tả. Trọng số 3 giúp thể loại chiếm ưu thế tuyệt đối trong TF-IDF.
4. **$\text{Description} \times 1$:** Mô tả sách cung cấp ngữ cảnh chi tiết nhưng chứa nhiều từ ngữ phổ quát. Giữ trọng số 1 để khai thác ngữ nghĩa ngách mà không làm loãng các thuộc tính chính.

---

### 3.2. Tiền xử lý văn bản & TF-IDF Vectorizer
Hệ thống sử dụng mô hình **TF-IDF (Term Frequency - Inverse Document Frequency)** có tinh chỉnh:

$$\text{TF-IDF}(t, d, D) = \text{TF}_{\text{sublinear}}(t, d) \times \text{IDF}_{\text{smooth}}(t, D)$$

Trong đó:
1. **Sublinear TF Scaling:**
   $$\text{TF}_{\text{sublinear}}(t, d) = 1 + \ln(\text{TF}(t, d)) \quad (\text{khi } \text{TF}(t, d) > 0)$$
   * **Tại sao dùng:** Một từ xuất hiện 20 lần trong phần mô tả dài không có nghĩa là nó quan trọng gấp 20 lần so với khi xuất hiện 1 lần. Hàm logarit làm mượt tần suất, kiềm chế sự thiên vị các cuốn sách có mô tả quá dài.
2. **Smooth IDF:**
   $$\text{IDF}_{\text{smooth}}(t, D) = \ln\left(\frac{1 + |D|}{1 + \text{DF}(t, D)}\right) + 1$$
   * **Tại sao dùng:** $|D|$ là tổng số sách trong kho, $\text{DF}(t, D)$ là số cuốn sách chứa từ $t$. Việc cộng thêm 1 ở tử và mẫu chống lỗi chia cho 0 (`ZeroDivisionError`) và ngăn giá trị IDF bị bằng 0 khi từ xuất hiện trong mọi tài liệu.

---

### 3.3. Đo lường Cosine Similarity
Sau khi vector hóa thành ma trận đặc trưng $V \in \mathbb{R}^{N \times 5000}$, độ tương đồng giữa hai cuốn sách $i$ và $j$ được tính bằng góc Cosine:

$$\text{CosineSimilarity}(v_i, v_j) = \frac{v_i \cdot v_j}{\|v_i\|_2 \times \|v_j\|_2} = \frac{\sum_{k=1}^M v_{ik} v_{jk}}{\sqrt{\sum_{k=1}^M v_{ik}^2} \times \sqrt{\sum_{k=1}^M v_{jk}^2}} \in [0, 1]$$

* **Tại sao dùng Cosine:** Cosine Similarity loại bỏ hoàn toàn sự chênh lệch về độ dài văn bản (chỉ quan tâm đến hướng ngữ nghĩa, không quan tâm đến độ lớn của vector).
* **Trích xuất Top-K:** Với mỗi sách $i$, đặt điểm tự thân $\text{Sim}(i, i) = -1.0$ để loại bỏ chính nó, sắp xếp giảm dần và lấy $K=10$ sách có điểm $> 0$, ghi vào bảng `book_similarities` (`similarity_type='CONTENT_BASED'`).

---

### 3.4. Bảng tham số & Cơ sở lựa chọn (CBF)
| Tham số | Giá trị | Cơ sở lựa chọn kỹ thuật |
|:---|:---:|:---|
| `ngram_range` | `(1, 2)` | Tiếng Việt có từ ghép có nghĩa độc lập (ví dụ: *học máy*, *trí tuệ nhân tạo* khác hoàn toàn *học*, *máy*, *trí tuệ* đứng riêng). Bắt N-gram 1 và 2 giúp giữ nguyên nghĩa của các cụm từ này. |
| `max_features` | `5000` | Đủ bao phủ toàn bộ vốn từ vựng học thuật, văn học và thể loại của hơn 10.000 đầu sách mà vẫn giữ kích thước ma trận trong RAM ở mức vài chục MB, tối ưu tốc độ tính toán. |
| `stop_words` | `45 từ dừng tiếng Việt` | Loại bỏ các hư từ phổ biến (`là`, `của`, `và`, `các`, `những`, `cuốn`, `sách`...) để tránh chúng chiếm trọng số cao vô ích. |
| `CBF_TOP_K` | `10` | 10 cuốn sách là số lượng hiển thị tối ưu cho một thanh Slider/Carousel trên giao diện người dùng. |

---

## 4. THUẬT TOÁN 2: ITEM-ITEM CO-PURCHASE (FREQUENTLY BOUGHT TOGETHER)
* **Tập tin nguồn:** `app/algorithms/co_purchase.py`
* **Mục tiêu:** Khai phá tri thức từ hành vi mua hàng thực tế của tập khách hàng. Hai cuốn sách dù nội dung khác nhau nhưng thường xuyên được đặt trong cùng một giỏ hàng sẽ được liên kết với nhau.

### 4.1. Lọc đơn hàng hợp lệ & Đếm tần suất
* Loại bỏ hoàn toàn các đơn có trạng thái `CANCELLED` (đã hủy) hoặc `RETURNED` (đã trả hàng).
* Chỉ xét các đơn hàng có từ 2 sản phẩm trở lên ($|\text{Basket}| \ge 2$).
* Với mỗi đơn chứa danh sách sách $B = \{b_1, b_2, \dots, b_m\}$, cập nhật:
  * Số lần xuất hiện đơn lẻ: $\text{OrderCount}(b) \leftarrow \text{OrderCount}(b) + 1$
  * Số lần xuất hiện của cặp sách không thứ tự: $\text{PairCount}(a, b) \leftarrow \text{PairCount}(a, b) + 1$

---

### 4.2. Vấn đề Best-Seller Bias & Chuẩn hóa Cosine Co-occurrence
Giả sử ta chỉ đếm số lần cặp sách $(a, b)$ cùng nằm trong một giỏ hàng: $\text{PairCount}(a, b)$.
* **Vấn đề nảy sinh:** Những cuốn sách "quốc dân" bán cực chạy (như *Đắc Nhân Tâm*) sẽ luôn nằm trong gợi ý của **mọi cuốn sách khác**, chỉ đơn giản vì nó được mua quá nhiều, chứ không phải vì nó có mối quan hệ mua kèm thực sự với cuốn sách đó.

Để triệt tiêu hiện tượng thiên vị sách bán chạy, thuật toán áp dụng chuẩn hóa Cosine trên tần suất đơn hàng:

$$\text{Score}(a, b) = \frac{\text{PairCount}(a, b)}{\sqrt{\text{OrderCount}(a) \times \text{OrderCount}(b)}}$$

#### Phân tích toán học:
* Mẫu số $\sqrt{\text{OrderCount}(a) \times \text{OrderCount}(b)}$ đóng vai trò phạt nặng (penalize) những cuốn sách có $\text{OrderCount}$ khổng lồ nhưng tỷ lệ đi kèm thực tế với cuốn sách đối diện lại thấp.
* Kết quả $\text{Score}(a, b) \in [0, 1]$: Điểm số chỉ đạt tối đa $1.0$ khi và chỉ khi sách $a$ hễ được mua là luôn đi kèm với sách $b$ và ngược lại.
* Mối quan hệ được lưu trữ **2 chiều đối xứng** ($a \rightarrow b$ và $b \rightarrow a$) với $K=10$ vào `book_similarities` (`similarity_type='ALSO_BOUGHT'`).

---

### 4.3. Bảng tham số & Cơ sở lựa chọn (Co-Purchase)
| Tham số | Giá trị | Cơ sở lựa chọn kỹ thuật |
|:---|:---:|:---|
| `Excluded Statuses` | `CANCELLED`, `RETURNED` | Đơn hủy hoặc trả hàng không phản ánh nhu cầu sở hữu thực tế của khách hàng, phải loại bỏ để tránh dữ liệu rác. |
| `Min Basket Size` | $\ge 2$ | Đơn hàng chỉ có 1 cuốn sách thì không thể tạo thành cặp mua chung. |
| `CO_PURCHASE_MIN_COUNT` | `1` | Ngưỡng xuất hiện tối thiểu để đưa vào xét tương đồng. Với các shop quy mô ban đầu, đặt là 1 giúp tận dụng tối đa dữ liệu giao dịch quý giá. |
| `CO_PURCHASE_TOP_K` | `10` | Lưu Top-10 cặp tương hỗ 2 chiều để hiển thị nhanh trên UI. |

---

## 5. THUẬT TOÁN 3: IMPLICIT COLLABORATIVE FILTERING (ALS)
* **Tập tin nguồn:** `app/algorithms/als_recommender.py`
* **Mục tiêu:** Phân tích hành vi tiêu dùng ngầm định trong quá khứ của người dùng để học các vector tiềm ẩn (latent vectors), từ đó dự đoán mức độ ưa thích của người dùng đối với các đầu sách họ chưa từng tiếp cận.

### 5.1. Mô hình hóa trọng số tương tác gốc (Base Weight)
Bảng `user_book_interactions` ghi nhận các hành động ngầm định với trọng số mặc định tăng dần theo mức độ đầu tư tâm lý:

| Hành động (`interaction_type`) | Trọng số gốc ($w_{\text{base}}$) | Ý nghĩa hành vi & Tâm lý học người dùng |
|:---|:---:|:---|
| `VIEW` | $1.0$ | Lướt xem trang chi tiết (mức độ quan tâm ban đầu). |
| `ADD_TO_CART` | $3.0$ | Đã đưa vào giỏ (ý định mua hàng cao). |
| `BUY` | $5.0$ | Đã bỏ tiền thanh toán thành công (xác nhận ưa thích cao nhất). |
| `RATING` | $1.0 \rightarrow 5.0$ | Số sao thực tế do người dùng trực tiếp đánh giá. |

---

### 5.2. Hàm suy giảm thời gian (Exponential Time-Decay)
Sở thích người dùng có tính trôi dạt (Concept Drift). Tương tác xảy ra gần đây phải có trọng số cao hơn tương tác trong quá khứ:

$$w(e) = w_{\text{base}} \times \exp(-\lambda \times \Delta t)$$

#### Phân tích chi tiết:
* $\Delta t$: Khoảng thời gian tính bằng ngày kể từ khi xảy ra tương tác đến thời điểm hiện tại:
  $$\Delta t = \frac{t_{\text{now}} - t_{\text{event}}}{86400}$$
* $\lambda = 0.05$ (`settings.TIME_DECAY_LAMBDA`): Hệ số suy giảm.
* **Chu kỳ bán rã (Half-life $t_{1/2}$):** Thời điểm mà trọng số hành vi giảm đi một nửa:
  $$t_{1/2} = \frac{\ln(2)}{\lambda} = \frac{0.69315}{0.05} \approx 13.86 \approx 14 \text{ ngày}$$
* **Hành vi theo thời gian thực tế với $\lambda = 0.05$:**
  * Ngay hôm nay ($\Delta t = 0$): $w = w_{\text{base}} \times e^0 = 1.0 \times w_{\text{base}}$ (giữ nguyên $100\%$).
  * Sau 14 ngày ($\Delta t = 14$): $w \approx 0.5 \times w_{\text{base}}$ (giảm $50\%$).
  * Sau 60 ngày ($\Delta t = 60$): $w \approx e^{-3.0} \times w_{\text{base}} \approx 0.05 \times w_{\text{base}}$ (giảm $95\%$).

---

### 5.3. Bão hòa tương tác (Logarithmic Saturation)
Nếu một người dùng liên tục click xem lại một cuốn sách 100 lần trong 1 tuần (hoặc bot cào dữ liệu), tổng trọng số không được phép tăng tuyến tính gây lệch ma trận:

$$R_{ui} = 1 + \ln\left(1 + \sum_{e \in E_{ui}} w(e)\right) = 1 + \text{log1p}\left(\sum_{e \in E_{ui}} w(e)\right)$$

* **Tại sao có công thức này:** Hàm $\ln(1 + x)$ có đạo hàm giảm dần $\frac{1}{1+x}$. Tương tác thứ 1 mang lại giá trị rất lớn, nhưng từ tương tác thứ 10 trở đi giá trị đóng góp tăng chậm lại, giúp triệt tiêu hoàn toàn spam click.

---

### 5.4. Hàm mục tiêu tối ưu hóa Implicit ALS (Hu-Koren-Volinsky)
Mô hình implicit ALS coi mọi cặp $(u, i)$ đều có thông tin:
1. **Mức độ ưu tiên nhị phân (Preference):**
   $$p_{ui} = \begin{cases} 1 & \text{nếu } R_{ui} > 0 \\ 0 & \text{nếu } R_{ui} = 0 \end{cases}$$
2. **Ma trận độ tin cậy (Confidence Matrix):**
   $$c_{ui} = 1 + \alpha R_{ui} \quad (\text{với } \alpha = 40.0)$$

Hàm mục tiêu cần tối thiểu hóa:

$$\mathcal{L}_{\text{ALS}} = \sum_{u=1}^M \sum_{i=1}^N c_{ui} \left( p_{ui} - x_u^T y_i \right)^2 + \lambda_{\text{reg}} \left( \sum_{u=1}^M \|x_u\|_2^2 + \sum_{i=1}^N \|y_i\|_2^2 \right)$$

* $x_u \in \mathbb{R}^K$: Vector tiềm ẩn của User $u$ ($K = 32$ factors).
* $y_i \in \mathbb{R}^K$: Vector tiềm ẩn của Sách $i$ ($K = 32$ factors).
* $\lambda_{\text{reg}} = 0.1$: Hệ số chính quy hóa chống Overfitting.

---

### 5.5. Cơ chế giải nghiệm đóng Alternating Least Squares
* **Cố định $Y$**, giải nghiệm đóng cho $x_u$:
  $$x_u = \left( Y^T C^u Y + \lambda_{\text{reg}} I \right)^{-1} Y^T C^u p_u$$
* **Cố định $X$**, giải nghiệm đóng cho $y_i$:
  $$y_i = \left( X^T C^i X + \lambda_{\text{reg}} I \right)^{-1} X^T C^i p_i$$
Thuật toán luân phiên cập nhật $X$ rồi đến $Y$ qua 15 vòng lặp (`iterations=15`) cho đến khi hàm mất mát hội tụ.
* **Hậu xử lý:** Tự động loại bỏ sách mà người dùng đã mua (`BUY Filter`) và sách đã ngừng kinh doanh (`active == False`).

---

### 5.6. Bảng tham số & Cơ sở lựa chọn (ALS)
| Tham số | Giá trị | Cơ sở lựa chọn kỹ thuật |
|:---|:---:|:---|
| `ALS_FACTORS` ($K$) | `32` | Số chiều tiềm ẩn vừa đủ biểu diễn các khía cạnh phong cách viết, thể loại, chủ đề của sách. Với tập dữ liệu vừa và nhỏ, chọn $K=32$ giúp chống Overfitting tốt hơn $K=64$ hay $128$. |
| `ALS_ALPHA` ($\alpha$) | `40.0` | Giá trị chuẩn mực được kiểm chứng trong nghiên cứu của Hu-Koren-Volinsky, giúp phân tách rõ nét giữa hành vi có chủ đích và các ô không tương tác. |
| `ALS_REGULARIZATION` ($\lambda_{\text{reg}}$) | `0.1` | Hệ số phạt L2 vừa đủ để giữ trọng số vector trong khoảng kiểm soát, tránh hiện tượng bùng nổ trọng số ở các sách có nhiều tương tác. |
| `ALS_ITERATIONS` | `15` | Sau 12-15 vòng lặp, nghiệm của ma trận ALS thường đã đạt trạng thái bão hòa, hàm mất mát giảm không đáng kể nếu chạy tiếp. |

---

## 6. THUẬT TOÁN 4: WEIGHTED HYBRID RECOMMENDER (MÔ HÌNH LAI GHÉP ĐỘNG)
* **Tập tin nguồn:** `app/algorithms/hybrid.py`
* **Vị trí UI:** "Gợi ý dành riêng cho bạn" trên Trang chủ.
* **Mục tiêu:** Khắc phục nhược điểm chí mạng của ALS thuần túy (không thể gợi ý sách mới do sách mới chưa có tương tác để tạo vector $y_i$). Mô hình kết hợp đồng thời ALS và Content-Based với cơ chế **Dynamic Item Confidence Weighting**.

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

---

### 6.1. Xây dựng Vector Hồ sơ sở thích người dùng (User Profile Vector)
Dựa vào lịch sử tương tác có trọng số suy giảm thời gian $w_b$ của người dùng $u$, vector sở thích của họ trong không gian TF-IDF được tổng hợp:

$$p_u = \sum_{b \in H_u} w_b \times v_b$$

Chuẩn hóa vector về độ dài đơn vị (L2-norm):

$$\hat{p}_u = \frac{p_u}{\|p_u\|_2}$$

Điểm tương đồng nội dung của user $u$ với mọi cuốn sách active $i$:

$$\text{Score}_{\text{CBF}}(u, i) = \hat{p}_u \cdot v_i \in [0, 1]$$

---

### 6.2. Chuẩn hóa điểm ALS (Min-Max Normalization)
Tích vô hướng giữa embedding user và item: $\text{RawScore}_{\text{ALS}}(u, i) = x_u^T y_i$. Vì điểm ALS thô có thể nằm ngoài khoảng $[0, 1]$, hệ thống áp dụng Min-Max Normalization:

$$\text{NormScore}_{\text{ALS}}(u, i) = \frac{\text{RawScore}_{\text{ALS}}(u, i) - \min(\text{ALS})}{\max(\text{ALS}) - \min(\text{ALS})}$$

*(Nếu sách mới chưa có trong ma trận ALS, điểm $\text{NormScore}_{\text{ALS}} = 0.0$)*.

---

### 6.3. Trọng số động theo độ trưởng thành của sách (Dynamic Item Confidence)
Đây là hạt nhân sáng tạo giải quyết Item Cold-Start. Trọng số kết hợp $\alpha_i$ không cố định mà thay đổi theo số lượng tương tác thực tế của cuốn sách đó:

$$\gamma_i = \min\left(1.0, \frac{\text{TotalInteractions}(i)}{\text{ITEM\_COLD\_START\_THRESHOLD}}\right)$$

$$\alpha_i = \alpha_{\text{base}} \times \gamma_i$$

Công thức lai ghép tổng quát:

$$\text{Score}_{\text{Hybrid}}(u, i) = \alpha_i \times \text{NormScore}_{\text{ALS}}(u, i) + (1 - \alpha_i) \times \text{Score}_{\text{CBF}}(u, i)$$

Với $\alpha_{\text{base}} = 0.65$ (`settings.HYBRID_ALPHA`) và $\text{ITEM\_COLD\_START\_THRESHOLD} = 5$:

---

### 6.4. Phân tích 3 kịch bản thực tế & Triệt tiêu Item Cold-Start
* **Trường hợp 1 — Sách mới vừa nhập kho ($\text{TotalInteractions} = 0$):**  
  $\gamma_i = 0.0 \implies \alpha_i = 0.0$.  
  $$\text{Score}_{\text{Hybrid}}(u, i) = \mathbf{1.0 \times \text{Score}_{\text{CBF}}(u, i)}$$  
  $\rightarrow$ Cuốn sách mới được gợi ý cho độc giả hoàn toàn dựa trên sự tương đồng nội dung với gu đọc của họ. **Item Cold-Start được xóa bỏ hoàn toàn!**
* **Trường hợp 2 — Sách đang tích lũy ($\text{TotalInteractions} = 2$):**  
  $\gamma_i = 2/5 = 0.4 \implies \alpha_i = 0.65 \times 0.4 = 0.26$.  
  $$\text{Score}_{\text{Hybrid}}(u, i) = \mathbf{0.26 \times \text{NormScore}_{\text{ALS}}(u, i) + 0.74 \times \text{Score}_{\text{CBF}}(u, i)}$$  
  $\rightarrow$ Mô hình tin tưởng $26\%$ vào tín hiệu cộng đồng và $74\%$ vào nội dung tương đồng.
* **Trường hợp 3 — Sách đã trưởng thành ($\text{TotalInteractions} \ge 5$):**  
  $\gamma_i = 1.0 \implies \alpha_i = 0.65$.  
  $$\text{Score}_{\text{Hybrid}}(u, i) = \mathbf{0.65 \times \text{NormScore}_{\text{ALS}}(u, i) + 0.35 \times \text{Score}_{\text{CBF}}(u, i)}$$  
  $\rightarrow$ Mô hình phát huy tối đa sức mạnh Collaborative Filtering cá nhân hóa cao.

---

## 7. MẠNG LƯỚI AN TOÀN COLD-START FALLBACK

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
* **Tập tin nguồn:** `app/algorithms/evaluation.py`
* **API Endpoint:** `GET /api/recsys/evaluate?top_k=10&strict=true&train_ratio=0.8`
* **Mục đích:** Cung cấp chỉ số khoa học để kiểm tra độ chính xác và chất lượng của mô hình **Hybrid (`FOR_YOU`)** định kỳ trước và sau khi huấn luyện lại.
* **Hai chế độ đánh giá:**
  * `strict=true` (**mặc định**, không data leakage): tách 80/20 theo thời gian trước, re-train mô hình Hybrid hoàn toàn trong RAM **chỉ trên tập train** (`compute_hybrid_recommendations_in_memory`), rồi mới chấm trên tập test. Không ghi đè bảng `user_recommendations`.
  * `strict=false` (legacy sanity check): đọc trực tiếp bảng `user_recommendations` đã lưu để kiểm tra nhanh; có rủi ro data leakage vì mô hình đã thấy tập test khi train.

### 8.1. Phân tách tập dữ liệu kiểm thử (Temporal Hold-out Split)
Với mỗi người dùng có $\ge 3$ tương tác (sắp tăng dần theo `created_at`):
* **Train Set:** $80\%$ tương tác đầu tiên theo trục thời gian (`train_ratio = 0.8`). User có $< 3$ tương tác vẫn được giữ trong tập train để bảo toàn tín hiệu cộng tác nhưng không đưa vào tính điểm.
* **Test Set (Ground Truth):** $20\%$ tương tác gần đây nhất. Code hiện tại lấy **mọi** `book_id` duy nhất xuất hiện trong 20% cuối (chưa lọc riêng `BUY`/`ADD_TO_CART`/`RATING >= 4`).

*(Lưu ý: module hiện tại đánh giá riêng mô hình **Hybrid `FOR_YOU`**, chưa chấm riêng hai bảng `CONTENT_BASED` và `ALSO_BOUGHT`.)*

---

### 8.2. Precision@K & Recall@K
$$\text{Precision@K} = \frac{|\text{Top-K Gợi ý} \cap \text{Sách Test}|}{K}$$

$$\text{Recall@K} = \frac{|\text{Top-K Gợi ý} \cap \text{Sách Test}|}{|\text{Sách Test}|}$$

* **Precision@K:** Đo lường độ chuẩn xác (trong K cuốn sách gợi ý, có bao nhiêu cuốn trúng đích).
* **Recall@K:** Đo lường độ bao phủ mục tiêu (trong toàn bộ sách người dùng thích, hệ thống tìm ra được bao nhiêu phần trăm).

---

### 8.3. NDCG@K (Normalized Discounted Cumulative Gain)
Đánh giá chất lượng của thứ tự xếp hạng. Một gợi ý đúng nằm ở vị trí số 1 phải có giá trị cao hơn vị trí số 10:

$$\text{DCG@K} = \sum_{i=1}^K \frac{\text{rel}_i}{\log_2(i + 1)}$$

$$\text{IDCG@K} = \sum_{i=1}^{\min(|\text{Sách Test}|, K)} \frac{1}{\log_2(i + 1)}$$

$$\text{NDCG@K} = \frac{\text{DCG@K}}{\text{IDCG@K}} \in [0.0, 1.0]$$

*(với $\text{rel}_i = 1$ nếu item ở thứ hạng $i$ thuộc tập Test, ngược lại $\text{rel}_i = 0$)*.

---

### 8.4. Catalog Coverage (%)
Đo lường tỷ lệ các cuốn sách khác nhau trong kho được hệ thống đưa vào danh sách gợi ý:

$$\text{Catalog Coverage} = \frac{|\text{Distinct Recommended Books}|}{|\text{Total Active Books}|} \times 100\%$$

* **Ý nghĩa:** Chỉ số Coverage cao chứng minh mô hình không bị "kẹt" trong việc chỉ gợi ý một vài cuốn sách phổ thông nổi tiếng (Filter Bubble) mà biết khai thác các cuốn sách ngách (Long Tail).

---

## 9. BẢNG TỔNG HỢP TOÀN BỘ SIÊU THAM SỐ HỆ THỐNG (HYPERPARAMETERS)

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
