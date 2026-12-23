from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.algorithms.evaluation import (
    compute_ndcg_at_k,
    compute_weighted_ndcg_at_k,
    evaluate_recommendations_strict_in_memory,
    split_user_interactions_temporal,
)


def test_compute_weighted_ndcg_at_k_prefers_higher_weight_first():
    weights = {1: 1.0, 2: 5.0}
    assert compute_weighted_ndcg_at_k(weights, [2, 1], k=2) == 1.0
    assert compute_weighted_ndcg_at_k(weights, [1, 2], k=2) < 1.0


def test_compute_ndcg_at_k_perfect_ranking():
    assert compute_ndcg_at_k({1, 2}, [1, 2, 3], k=3) == 1.0


def test_compute_ndcg_at_k_zero_hits():
    assert compute_ndcg_at_k({10, 20}, [1, 2, 3], k=3) == 0.0


def test_compute_ndcg_at_k_partial_ranking():
    score = compute_ndcg_at_k({2}, [1, 2, 3], k=3)
    assert 0.6 < score < 0.7


def test_split_user_interactions_temporal_preserves_order():
    history = [1, 2, 3, 4, 5]
    train, test = split_user_interactions_temporal(history, train_ratio=0.8)
    assert train == [1, 2, 3, 4]
    assert test == [5]


def test_split_user_interactions_temporal_short_history():
    train, test = split_user_interactions_temporal([1])
    assert train == [1]
    assert test == []


def test_strict_offline_evaluation_no_leakage():
    now = datetime.now(timezone.utc)
    books = [
        SimpleNamespace(id=1, title="Python Cơ Bản", author="An", category_id=1, description="Học lập trình Python"),
        SimpleNamespace(id=2, title="Python Nâng Cao", author="An", category_id=1, description="Lập trình hướng đối tượng Python"),
        SimpleNamespace(id=3, title="Machine Learning", author="Bình", category_id=1, description="Học máy với Python"),
        SimpleNamespace(id=4, title="Nấu Ăn Ngon", author="Chi", category_id=2, description="Món ăn gia đình Việt Nam"),
        SimpleNamespace(id=5, title="Ẩm Thực Miền Trung", author="Chi", category_id=2, description="Đặc sản món ăn miền Trung"),
    ]
    categories = {1: "Công nghệ thông tin", 2: "Ẩm thực"}
    interactions = [
        SimpleNamespace(user_id=1, book_id=1, interaction_type="VIEW", weight=1.0, created_at=now - timedelta(days=5)),
        SimpleNamespace(user_id=1, book_id=2, interaction_type="BUY", weight=5.0, created_at=now - timedelta(days=4)),
        SimpleNamespace(user_id=1, book_id=3, interaction_type="VIEW", weight=1.0, created_at=now - timedelta(days=1)),
        SimpleNamespace(user_id=2, book_id=4, interaction_type="VIEW", weight=1.0, created_at=now - timedelta(days=5)),
        SimpleNamespace(user_id=2, book_id=5, interaction_type="VIEW", weight=1.0, created_at=now - timedelta(days=4)),
        SimpleNamespace(user_id=2, book_id=1, interaction_type="VIEW", weight=1.0, created_at=now - timedelta(days=1)),
    ]

    result = evaluate_recommendations_strict_in_memory(
        active_books=books,
        categories=categories,
        interactions=interactions,
        top_k=3,
        train_ratio=0.8,
    )

    assert result["status"] == "success"
    assert result["mode"] == "strict_offline_holdout"
    assert result["data_leakage"] is False
    metrics = result["metrics"]
    assert metrics["evaluated_users"] == 2
    assert 0.0 <= metrics["precision_at_3"] <= 1.0
    assert 0.0 <= metrics["recall_at_3"] <= 1.0
    assert 0.0 <= metrics["hit_rate_at_3"] <= 1.0
    assert 0.0 <= metrics["ndcg_at_3"] <= 1.0
    assert 0.0 <= metrics["weighted_ndcg_at_3"] <= 1.0
    assert 0.0 <= metrics["catalog_coverage_pct"] <= 100.0
    assert "trending_baseline" in result["comparison"]
    assert "hybrid" in result["comparison"]
    assert result["comparison"]["trending_baseline"]["evaluated_users"] == 2
