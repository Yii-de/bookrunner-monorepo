import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.algorithms.evaluation import compute_ndcg_at_k, split_user_interactions_temporal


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
