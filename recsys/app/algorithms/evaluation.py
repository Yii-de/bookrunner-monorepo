"""
Module đo lường và đánh giá chất lượng mô hình gợi ý RecSys (Evaluation Metrics).
Hiện thực hóa Mục 11 trong RECSYS_DOCUMENTATION.md.

Chỉ số đo lường:
  1. Precision@K (K=10): Tỷ lệ sách gợi ý mà người dùng thực sự quan tâm trong tập Test.
  2. Recall@K (K=10): Tỷ lệ sách người dùng thích được hệ thống tìm ra thành công.
  3. NDCG@K (Normalized Discounted Cumulative Gain): Đánh giá chất lượng thứ tự xếp hạng.
  4. Catalog Coverage (%): Độ phủ của toàn bộ danh mục sách trong kết quả gợi ý.
"""
import math
import logging
from collections import defaultdict
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.book import Book, Category
from app.models.interaction import UserBookInteraction
from app.models.recommendation import UserRecommendation
from app.config import get_settings
from app.algorithms.hybrid import compute_hybrid_recommendations_in_memory
from app.algorithms.als_recommender import _load_all_interactions

logger = logging.getLogger(__name__)
settings = get_settings()


def compute_ndcg_at_k(actual_items: set, recommended_items: list, k: int) -> float:
    r"""
    Tính Normalized Discounted Cumulative Gain tại Top-K.
    DCG@K = \sum_{i=1}^K \frac{rel_i}{\log_2(i + 1)}
    với rel_i = 1 nếu item ở vị trí i thuộc actual_items, ngược lại = 0.
    """
    dcg = 0.0
    for i, item in enumerate(recommended_items[:k]):
        if item in actual_items:
            dcg += 1.0 / math.log2(i + 2)  # i là 0-indexed, vị trí 1 là log2(2) = 1

    ideal_hits = min(len(actual_items), k)
    if ideal_hits == 0:
        return 0.0

    idcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_hits))
    return dcg / idcg if idcg > 0 else 0.0


def compute_weighted_ndcg_at_k(actual_weights: dict[int, float], recommended_items: list, k: int) -> float:
    """
    Tính Weighted NDCG@K với graded relevance (dựa theo weight tương tác: BUY > CART > VIEW).
    DCG@K = Σ rel_i / log2(i + 2).
    """
    if not actual_weights:
        return 0.0

    dcg = 0.0
    for i, item in enumerate(recommended_items[:k]):
        rel = float(actual_weights.get(item, 0.0))
        if rel > 0.0:
            dcg += rel / math.log2(i + 2)

    ideal_rels = sorted((float(v) for v in actual_weights.values() if v > 0.0), reverse=True)[:k]
    if not ideal_rels:
        return 0.0

    idcg = sum(rel / math.log2(i + 2) for i, rel in enumerate(ideal_rels))
    return dcg / idcg if idcg > 0 else 0.0


def _compute_trending_baseline_recs(
    train_interactions: list,
    active_book_ids: set[int],
    target_user_ids: set[int],
    top_k: int,
) -> dict[int, list[int]]:
    """
    Baseline độ phổ biến (Trending/Popularity) CHỈ tính trên tập train (không data leakage).
    Loại sách user đã BUY trong tập train giống Hybrid để so sánh công bằng.
    """
    popularity: dict[int, float] = defaultdict(float)
    bought_in_train: dict[int, set[int]] = defaultdict(set)

    for inter in train_interactions:
        if inter.book_id in active_book_ids:
            popularity[inter.book_id] += float(inter.weight)
        if inter.interaction_type == "BUY":
            bought_in_train[inter.user_id].add(inter.book_id)

    ranked_books = [bid for bid, _score in sorted(popularity.items(), key=lambda x: x[1], reverse=True)]
    recs: dict[int, list[int]] = {}
    for uid in target_user_ids:
        bought = bought_in_train.get(uid, set())
        recs[uid] = [bid for bid in ranked_books if bid not in bought][:top_k]
    return recs


def split_user_interactions_temporal(user_history: list, train_ratio: float = 0.8) -> tuple[list, list]:
    """
    Tách lịch sử tương tác theo thời gian (chronological hold-out split) để tránh data leakage.
    Trả về (train_history, test_history).
    """
    if len(user_history) < 2:
        return user_history, []
    split_idx = max(1, min(len(user_history) - 1, int(len(user_history) * train_ratio)))
    return user_history[:split_idx], user_history[split_idx:]


def _score_recommendations(
    recs_by_user: dict[int, list[int]],
    test_by_user: dict[int, set[int]],
    total_active_books: int,
    distinct_rec_books: set[int],
    top_k: int,
    test_weights_by_user: dict[int, dict[int, float]] | None = None,
) -> dict:
    """Tính trung bình Precision@K, Recall@K, HitRate@K, NDCG@K, Weighted NDCG@K và Catalog Coverage (%)."""
    coverage_pct = (
        round((len(distinct_rec_books) / total_active_books) * 100.0, 2)
        if total_active_books > 0
        else 0.0
    )

    precisions, recalls, hit_rates, ndcgs, weighted_ndcgs = [], [], [], [], []
    evaluated_users_count = 0

    for user_id, test_book_ids in test_by_user.items():
        if not test_book_ids:
            continue
        rec_books = recs_by_user.get(user_id, [])
        if not rec_books:
            continue

        top_k_recs = rec_books[:top_k]
        hits = len(set(top_k_recs) & test_book_ids)

        precisions.append(hits / float(top_k))
        recalls.append(hits / float(len(test_book_ids)))
        hit_rates.append(1.0 if hits > 0 else 0.0)
        ndcgs.append(compute_ndcg_at_k(test_book_ids, top_k_recs, top_k))
        if test_weights_by_user is not None:
            weighted_ndcgs.append(
                compute_weighted_ndcg_at_k(test_weights_by_user.get(user_id, {}), top_k_recs, top_k)
            )
        evaluated_users_count += 1

    avg_precision = round(sum(precisions) / len(precisions), 4) if precisions else 0.0
    avg_recall = round(sum(recalls) / len(recalls), 4) if recalls else 0.0
    avg_hit_rate = round(sum(hit_rates) / len(hit_rates), 4) if hit_rates else 0.0
    avg_ndcg = round(sum(ndcgs) / len(ndcgs), 4) if ndcgs else 0.0
    avg_weighted_ndcg = round(sum(weighted_ndcgs) / len(weighted_ndcgs), 4) if weighted_ndcgs else avg_ndcg

    return {
        f"precision_at_{top_k}": avg_precision,
        f"recall_at_{top_k}": avg_recall,
        f"hit_rate_at_{top_k}": avg_hit_rate,
        f"ndcg_at_{top_k}": avg_ndcg,
        f"weighted_ndcg_at_{top_k}": avg_weighted_ndcg,
        "catalog_coverage_pct": coverage_pct,
        "total_active_books": total_active_books,
        "distinct_recommended_books": len(distinct_rec_books),
        "evaluated_users": evaluated_users_count,
        "top_k": top_k,
    }


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def evaluate_recommendations_strict_in_memory(
    active_books: list,
    categories: dict[int, str],
    interactions: list,
    top_k: int = 10,
    train_ratio: float = 0.8,
) -> dict:
    """
    Strict offline evaluation (không data leakage):
      - Với mỗi user có >= 3 tương tác, tách temporal hold-out theo created_at.
      - User có < 3 tương tác vẫn giữ lại trong tập train nhưng không đưa vào chấm điểm.
      - Huấn luyện lại Hybrid (ALS + TF-IDF CBF) hoàn toàn trong RAM CHỈ trên tập train.
      - Chấm Precision@K, Recall@K, NDCG@K trên tập test (20% tương tác gần nhất).
    """
    user_interactions = defaultdict(list)
    for row in sorted(interactions, key=lambda r: (r.user_id, _to_utc(r.created_at))):
        user_interactions[row.user_id].append(row)

    train_interactions = []
    train_seen_by_user: dict[int, set[int]] = defaultdict(set)
    test_by_user: dict[int, set[int]] = {}
    test_weights_by_user: dict[int, dict[int, float]] = {}
    new_test_by_user: dict[int, set[int]] = {}
    new_test_weights_by_user: dict[int, dict[int, float]] = {}
    overlap_books = 0
    total_test_books = 0

    for user_id, user_history in user_interactions.items():
        if len(user_history) < 3:
            train_interactions.extend(user_history)
            for item in user_history:
                train_seen_by_user[user_id].add(item.book_id)
            continue
        train_hist, test_hist = split_user_interactions_temporal(user_history, train_ratio=train_ratio)
        train_interactions.extend(train_hist)
        seen_in_train = {item.book_id for item in train_hist}
        train_seen_by_user[user_id].update(seen_in_train)

        test_ids = {item.book_id for item in test_hist}
        if test_ids:
            test_by_user[user_id] = test_ids
            w_map: dict[int, float] = {}
            for item in test_hist:
                w = float(getattr(item, "weight", 1.0))
                w_map[item.book_id] = max(w_map.get(item.book_id, 0.0), w)
            test_weights_by_user[user_id] = w_map

            overlap_books += len(test_ids & seen_in_train)
            total_test_books += len(test_ids)
            new_ids = test_ids - seen_in_train
            if new_ids:
                new_test_by_user[user_id] = new_ids
                new_test_weights_by_user[user_id] = {bid: w_map[bid] for bid in new_ids}

    train_test_overlap_pct = round((overlap_books / total_test_books) * 100.0, 2) if total_test_books else 0.0

    if not test_by_user:
        return {
            "status": "warning",
            "mode": "strict_offline_holdout",
            "data_leakage": False,
            "train_ratio": train_ratio,
            "message": "Không có user nào đủ >= 3 tương tác để tách train/test.",
            "metrics": _score_recommendations({}, {}, len(active_books), set(), top_k),
            "comparison": {},
            "discovery": {},
            "train_test_overlap_pct": 0.0,
        }

    # Lấy đủ ứng viên để có thể lọc bỏ sách đã xem cho chỉ số New-Item Discovery
    raw_recs_pool = compute_hybrid_recommendations_in_memory(
        active_books=active_books,
        categories=categories,
        interactions=train_interactions,
        target_user_ids=set(test_by_user.keys()),
        top_k=len(active_books),
    )
    recs_by_user = {uid: [bid for bid, _score in items[:top_k]] for uid, items in raw_recs_pool.items()}
    distinct_rec_books = {bid for bids in recs_by_user.values() for bid in bids}

    metrics = _score_recommendations(
        recs_by_user=recs_by_user,
        test_by_user=test_by_user,
        total_active_books=len(active_books),
        distinct_rec_books=distinct_rec_books,
        top_k=top_k,
        test_weights_by_user=test_weights_by_user,
    )

    active_book_ids = {b.id for b in active_books}
    trending_recs_pool = _compute_trending_baseline_recs(
        train_interactions=train_interactions,
        active_book_ids=active_book_ids,
        target_user_ids=set(test_by_user.keys()),
        top_k=len(active_books),
    )
    trending_recs = {uid: bids[:top_k] for uid, bids in trending_recs_pool.items()}
    distinct_trending_books = {bid for bids in trending_recs.values() for bid in bids}
    trending_metrics = _score_recommendations(
        recs_by_user=trending_recs,
        test_by_user=test_by_user,
        total_active_books=len(active_books),
        distinct_rec_books=distinct_trending_books,
        top_k=top_k,
        test_weights_by_user=test_weights_by_user,
    )

    # New-Item Discovery: loại TOÀN BỘ sách user đã từng tương tác ở train (VIEW/CART/BUY/RATING)
    discovery_hybrid_recs = {
        uid: [bid for bid, _s in items if bid not in train_seen_by_user[uid]][:top_k]
        for uid, items in raw_recs_pool.items()
    }
    discovery_trending_recs = {
        uid: [bid for bid in bids if bid not in train_seen_by_user[uid]][:top_k]
        for uid, bids in trending_recs_pool.items()
    }
    discovery_hybrid_metrics = _score_recommendations(
        recs_by_user=discovery_hybrid_recs,
        test_by_user=new_test_by_user,
        total_active_books=len(active_books),
        distinct_rec_books={bid for bids in discovery_hybrid_recs.values() for bid in bids},
        top_k=top_k,
        test_weights_by_user=new_test_weights_by_user,
    )
    discovery_trending_metrics = _score_recommendations(
        recs_by_user=discovery_trending_recs,
        test_by_user=new_test_by_user,
        total_active_books=len(active_books),
        distinct_rec_books={bid for bids in discovery_trending_recs.values() for bid in bids},
        top_k=top_k,
        test_weights_by_user=new_test_weights_by_user,
    )

    avg_precision = metrics[f"precision_at_{top_k}"]
    avg_recall = metrics[f"recall_at_{top_k}"]
    avg_hit_rate = metrics[f"hit_rate_at_{top_k}"]
    avg_ndcg = metrics[f"ndcg_at_{top_k}"]
    coverage_pct = metrics["catalog_coverage_pct"]

    return {
        "status": "success",
        "mode": "strict_offline_holdout",
        "data_leakage": False,
        "train_ratio": train_ratio,
        "train_test_overlap_pct": train_test_overlap_pct,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "note": (
            f"Strict offline validation: Hybrid model re-trained in RAM on {int(train_ratio * 100)}% "
            f"earliest interactions per user and evaluated on {round((1 - train_ratio) * 100)}% latest "
            "interactions (DB user_recommendations untouched)."
        ),
        "metrics": metrics,
        "comparison": {
            "hybrid": metrics,
            "trending_baseline": trending_metrics,
        },
        "discovery": {
            "hybrid": discovery_hybrid_metrics,
            "trending_baseline": discovery_trending_metrics,
        },
        "summary": (
            f"[Strict] Precision@{top_k} = {avg_precision*100:.2f}%, "
            f"Recall@{top_k} = {avg_recall*100:.2f}%, "
            f"HitRate@{top_k} = {avg_hit_rate*100:.2f}%, "
            f"NDCG@{top_k} = {avg_ndcg:.4f}, "
            f"Độ phủ: {coverage_pct}% ({len(distinct_rec_books)}/{len(active_books)} sách). "
            f"Sách lặp train→test: {train_test_overlap_pct}%."
        ),
    }


def evaluate_recommendations(
    db: Session,
    top_k: int = 10,
    train_ratio: float = 0.8,
    strict: bool = True,
) -> dict:
    """
    Đánh giá chất lượng mô hình gợi ý Hybrid (FOR_YOU).

    Args:
        db: SQLAlchemy Session
        top_k: Số gợi ý đầu bảng dùng để chấm điểm
        train_ratio: Tỷ lệ tập train trong temporal hold-out (mặc định 0.8)
        strict:
          - True (mặc định): tách train/test trước, train Hybrid trong RAM chỉ trên tập train
            để tránh data leakage, KHÔNG ghi đè bảng user_recommendations.
          - False: đọc trực tiếp user_recommendations đã lưu để sanity check nhanh
            (có rủi ro data leakage vì mô hình đã thấy tập test lúc train).
    """
    logger.info(
        f"📊 [Evaluation] Bắt đầu đánh giá mô hình RecSys tại Top-{top_k} "
        f"(strict={strict}, train_ratio={train_ratio})..."
    )

    interactions = (
        db.query(
            UserBookInteraction.user_id,
            UserBookInteraction.book_id,
            UserBookInteraction.interaction_type,
            UserBookInteraction.weight,
            UserBookInteraction.created_at
        )
        .order_by(UserBookInteraction.user_id, UserBookInteraction.created_at.asc())
        .all()
    )

    if strict:
        interactions, _real_user_ids = _load_all_interactions(db)
        active_books = db.query(Book).filter(Book.active == True).all()
        category_ids = {b.category_id for b in active_books if b.category_id is not None}
        categories = (
            {c.id: c.name for c in db.query(Category).filter(Category.id.in_(category_ids)).all()}
            if category_ids
            else {}
        )
        result = evaluate_recommendations_strict_in_memory(
            active_books=active_books,
            categories=categories,
            interactions=interactions,
            top_k=top_k,
            train_ratio=train_ratio,
        )
        logger.info(f"✅ [Evaluation] Hoàn thành đánh giá strict: {result.get('summary', result.get('message'))}")
        return result

    # Legacy mode: chấm trên bảng user_recommendations đã lưu (sanity check nhanh)
    total_active_books = db.query(Book.id).filter(Book.active == True).count()
    recs_by_user = defaultdict(list)
    user_recs = (
        db.query(UserRecommendation.user_id, UserRecommendation.book_id, UserRecommendation.rank_order)
        .filter(UserRecommendation.recommendation_type == settings.RECOMMENDATION_TYPE)
        .order_by(UserRecommendation.user_id, UserRecommendation.rank_order.asc())
        .all()
    )
    distinct_rec_books = set()
    for uid, bid, _rank in user_recs:
        recs_by_user[uid].append(bid)
        distinct_rec_books.add(bid)

    if not recs_by_user:
        return {
            "status": "warning",
            "mode": "stored_recommendations_check",
            "data_leakage_risk": True,
            "message": "Bảng user_recommendations trống. Vui lòng chạy huấn luyện trước khi đánh giá.",
            "metrics": _score_recommendations({}, {}, total_active_books, distinct_rec_books, top_k),
        }

    user_interactions = defaultdict(list)
    for row in interactions:
        user_interactions[row.user_id].append(row)

    test_by_user = {}
    for user_id in recs_by_user.keys():
        user_history = user_interactions.get(user_id, [])
        if len(user_history) < 3:
            continue
        _train_history, test_history = split_user_interactions_temporal(user_history, train_ratio=train_ratio)
        test_ids = {item.book_id for item in test_history}
        if test_ids:
            test_by_user[user_id] = test_ids

    metrics = _score_recommendations(
        recs_by_user=recs_by_user,
        test_by_user=test_by_user,
        total_active_books=total_active_books,
        distinct_rec_books=distinct_rec_books,
        top_k=top_k,
    )
    avg_precision = metrics[f"precision_at_{top_k}"]
    avg_recall = metrics[f"recall_at_{top_k}"]
    avg_ndcg = metrics[f"ndcg_at_{top_k}"]
    coverage_pct = metrics["catalog_coverage_pct"]

    result = {
        "status": "success",
        "mode": "stored_recommendations_check",
        "data_leakage_risk": True,
        "train_ratio": train_ratio,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "note": "Evaluated against stored user_recommendations (may leak test interactions). Use strict=true for leak-free validation.",
        "metrics": metrics,
        "summary": (
            f"[Stored] Precision@{top_k} = {avg_precision*100:.2f}%, "
            f"Recall@{top_k} = {avg_recall*100:.2f}%, NDCG@{top_k} = {avg_ndcg:.4f}, "
            f"Độ phủ danh mục: {coverage_pct}% ({len(distinct_rec_books)}/{total_active_books} sách)."
        ),
    }

    logger.info(f"✅ [Evaluation] Hoàn thành đánh giá: {result['summary']}")
    return result
