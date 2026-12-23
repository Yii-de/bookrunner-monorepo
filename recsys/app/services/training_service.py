"""
Training Service — lớp trung gian điều phối việc gọi các thuật toán RecSys.
Được gọi bởi API Router, không chứa logic thuật toán.
Tích hợp Training Mutex Lock để ngăn ngừa race condition khi có nhiều tác vụ train đồng thời.
"""
import logging
import threading
from sqlalchemy.orm import Session
from app.algorithms.content_based import run_content_based_training
from app.algorithms.als_recommender import run_collaborative_filtering_training
from app.algorithms.co_purchase import run_co_purchase_training
from app.algorithms.hybrid import run_hybrid_recommendation_training

logger = logging.getLogger(__name__)

# Mutex Lock để đảm bảo chỉ có tối đa 1 tiến trình huấn luyện tại một thời điểm
_training_lock = threading.Lock()


class TrainingService:

    @staticmethod
    def train_content_based(db: Session) -> dict:
        """Kích hoạt toàn bộ pipeline Content-Based Filtering."""
        if not _training_lock.acquire(blocking=False):
            raise RuntimeError("Một tác vụ huấn luyện RecSys khác đang được thực thi. Vui lòng thử lại sau.")
        try:
            return run_content_based_training(db)
        finally:
            _training_lock.release()

    @staticmethod
    def train_collaborative(db: Session) -> dict:
        """Kích hoạt toàn bộ pipeline Collaborative Filtering ALS (độc lập)."""
        if not _training_lock.acquire(blocking=False):
            raise RuntimeError("Một tác vụ huấn luyện RecSys khác đang được thực thi. Vui lòng thử lại sau.")
        try:
            return run_collaborative_filtering_training(db)
        finally:
            _training_lock.release()

    @staticmethod
    def train_co_purchase(db: Session) -> dict:
        """Kích hoạt pipeline Item-Item Co-Purchase (Frequently Bought Together)."""
        if not _training_lock.acquire(blocking=False):
            raise RuntimeError("Một tác vụ huấn luyện RecSys khác đang được thực thi. Vui lòng thử lại sau.")
        try:
            return run_co_purchase_training(db)
        finally:
            _training_lock.release()

    @staticmethod
    def train_hybrid(db: Session, alpha: float = None) -> dict:
        """Kích hoạt pipeline Gợi ý Lai ghép (Weighted Hybrid: ALS + Content-Based)."""
        if not _training_lock.acquire(blocking=False):
            raise RuntimeError("Một tác vụ huấn luyện RecSys khác đang được thực thi. Vui lòng thử lại sau.")
        try:
            return run_hybrid_recommendation_training(db, alpha=alpha)
        finally:
            _training_lock.release()

    @staticmethod
    def train_all(db: Session) -> dict:
        """
        Kích hoạt toàn bộ pipeline RecSys tối ưu:
        1. Content-Based Filtering (trích xuất đặc trưng sách & book_similarities)
        2. Item-Item Co-Purchase (tính FBT từ order_items)
        3. Hybrid Recommender (kết hợp tối ưu ALS + CBF với trọng số động ghi vào user_recommendations)

        Lưu ý tối ưu: Không cần chạy bước ALS độc lập vì Hybrid tự động huấn luyện ALS
        và ghi đè user_recommendations, giúp tiết kiệm 50% thời gian chạy và tránh thrashing DB.
        """
        if not _training_lock.acquire(blocking=False):
            raise RuntimeError("Một tác vụ huấn luyện RecSys khác đang được thực thi. Vui lòng thử lại sau.")
        try:
            logger.info("🔄 [TrainingService] Chạy toàn bộ pipeline RecSys tối ưu (CBF → Co-Purchase → Hybrid)...")
            cbf_result = run_content_based_training(db)
            co_purchase_result = run_co_purchase_training(db)
            hybrid_result = run_hybrid_recommendation_training(db)
            return {
                "content_based": cbf_result,
                "co_purchase": co_purchase_result,
                "hybrid": hybrid_result,
            }
        finally:
            _training_lock.release()
