"""
Leakage-free offline evaluation benchmark for BookRunner RecSys.

Compares Content-Based (TF-IDF), Collaborative Filtering (Implicit ALS),
and Weighted Hybrid (ALS + CBF with dynamic cold-start weighting)
using a strict per-user chronological 80/20 hold-out split.

Usage:
    cd recsys
    python scripts/benchmark_offline_eval.py --top-k 10 --alpha 0.65
"""
import argparse
import os
import sys
from collections import defaultdict
from pathlib import Path

os.environ["OPENBLAS_NUM_THREADS"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import scipy.sparse as sparse
from implicit.als import AlternatingLeastSquares
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

from app.algorithms.content_based import VIETNAMESE_STOP_WORDS, _build_book_document
from app.algorithms.evaluation import compute_ndcg_at_k, split_user_interactions_temporal
from app.config import get_settings
from app.database import SessionLocal
from app.models.book import Book, Category
from app.models.interaction import UserBookInteraction


def _min_max_norm(scores: np.ndarray) -> np.ndarray:
    s_min = float(np.min(scores))
    s_max = float(np.max(scores))
    if s_max - s_min < 1e-9:
        return np.zeros_like(scores, dtype=np.float32)
    return ((scores - s_min) / (s_max - s_min)).astype(np.float32)


def _evaluate_model(name: str, recs_by_user: dict, test_by_user: dict, total_books: int, top_k: int) -> dict:
    precisions, recalls, ndcgs = [], [], []
    recommended_pool = set()

    for user_id, test_items in test_by_user.items():
        if not test_items or user_id not in recs_by_user:
            continue
        top_recs = recs_by_user[user_id][:top_k]
        recommended_pool.update(top_recs)
        hits = len(set(top_recs) & test_items)
        precisions.append(hits / float(top_k))
        recalls.append(hits / float(len(test_items)))
        ndcgs.append(compute_ndcg_at_k(test_items, top_recs, top_k))

    n = len(precisions)
    return {
        "model": name,
        "users": n,
        f"P@{top_k}": round(sum(precisions) / n, 4) if n else 0.0,
        f"R@{top_k}": round(sum(recalls) / n, 4) if n else 0.0,
        f"NDCG@{top_k}": round(sum(ndcgs) / n, 4) if n else 0.0,
        "Coverage%": round((len(recommended_pool) / total_books) * 100.0, 2) if total_books else 0.0,
    }


def run_benchmark(top_k: int = 10, alpha: float = 0.65, train_ratio: float = 0.8) -> None:
    settings = get_settings()
    db = SessionLocal()
    try:
        active_books = db.query(Book).filter(Book.active == True).all()
        if len(active_books) < 2:
            print("Not enough active books to run benchmark.")
            return

        category_ids = {b.category_id for b in active_books if b.category_id is not None}
        categories = (
            {c.id: c.name for c in db.query(Category).filter(Category.id.in_(category_ids)).all()}
            if category_ids
            else {}
        )

        book_ids = [b.id for b in active_books]
        book_to_idx = {bid: idx for idx, bid in enumerate(book_ids)}
        n_books = len(book_ids)

        # Build TF-IDF normalized matrix for CBF
        documents = [_build_book_document(b, categories.get(b.category_id, "")) for b in active_books]
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=settings.CBF_MAX_FEATURES,
            stop_words=VIETNAMESE_STOP_WORDS,
            sublinear_tf=True,
            min_df=1,
        )
        tfidf_norm = normalize(vectorizer.fit_transform(documents), norm="l2", axis=1)

        # Load & split interactions chronologically per user
        interactions = (
            db.query(UserBookInteraction)
            .order_by(UserBookInteraction.user_id, UserBookInteraction.created_at.asc())
            .all()
        )
        by_user = defaultdict(list)
        for inter in interactions:
            if inter.book_id in book_to_idx:
                by_user[inter.user_id].append(inter)

        train_rows = []
        test_by_user = {}
        item_train_counts = np.zeros(n_books, dtype=np.float32)
        user_train_items = defaultdict(list)

        for uid, hist in by_user.items():
            if len(hist) < 3:
                continue
            train_hist, test_hist = split_user_interactions_temporal(hist, train_ratio=train_ratio)
            if not test_hist:
                continue
            train_rows.extend(train_hist)
            test_by_user[uid] = {r.book_id for r in test_hist}
            for r in train_hist:
                bidx = book_to_idx[r.book_id]
                item_train_counts[bidx] += 1.0
                user_train_items[uid].append((bidx, float(r.weight or 1.0)))

        eval_users = sorted(test_by_user.keys())
        if not eval_users:
            print("Not enough users with >= 3 interactions for temporal split.")
            return

        user_to_idx = {uid: i for i, uid in enumerate(eval_users)}
        rows = [user_to_idx[r.user_id] for r in train_rows if r.user_id in user_to_idx]
        cols = [book_to_idx[r.book_id] for r in train_rows if r.user_id in user_to_idx]
        vals = [float(r.weight or 1.0) for r in train_rows if r.user_id in user_to_idx]

        user_item_csr = sparse.csr_matrix((vals, (rows, cols)), shape=(len(eval_users), n_books))
        als_model = AlternatingLeastSquares(
            factors=settings.ALS_FACTORS,
            iterations=settings.ALS_ITERATIONS,
            regularization=settings.ALS_REGULARIZATION,
            random_state=42,
        )
        als_model.fit(user_item_csr * settings.ALS_ALPHA)

        threshold = float(max(1, settings.ITEM_COLD_START_THRESHOLD))
        alpha_vec = alpha * np.minimum(1.0, item_train_counts / threshold)

        cbf_recs, als_recs, hybrid_recs = {}, {}, {}

        for uid in eval_users:
            uidx = user_to_idx[uid]
            seen_idxs = {bidx for bidx, _ in user_train_items[uid]}

            # CBF user profile score
            profile = np.zeros((1, tfidf_norm.shape[1]), dtype=np.float32)
            for bidx, w in user_train_items[uid]:
                profile += tfidf_norm[bidx].toarray() * w
            cbf_scores = np.asarray(tfidf_norm @ profile.T).ravel().astype(np.float32)
            cbf_norm = _min_max_norm(cbf_scores)

            # ALS score
            als_scores = als_model.item_factors @ als_model.user_factors[uidx]
            als_norm = _min_max_norm(als_scores)

            # Weighted Hybrid with dynamic cold-start alpha_i
            hybrid_scores = alpha_vec * als_norm + (1.0 - alpha_vec) * cbf_norm

            for target, scores in ((cbf_recs, cbf_scores), (als_recs, als_scores), (hybrid_recs, hybrid_scores)):
                masked = scores.copy()
                for sidx in seen_idxs:
                    masked[sidx] = -1e9
                top_idxs = np.argsort(-masked)[:top_k]
                target[uid] = [book_ids[i] for i in top_idxs]

        results = [
            _evaluate_model("CBF (TF-IDF)", cbf_recs, test_by_user, n_books, top_k),
            _evaluate_model("ALS (Implicit)", als_recs, test_by_user, n_books, top_k),
            _evaluate_model(f"Hybrid (a={alpha})", hybrid_recs, test_by_user, n_books, top_k),
        ]

        print(f"\nOffline Temporal Hold-out Benchmark (train={int(train_ratio*100)}%, test={int((1-train_ratio)*100)}%, K={top_k})")
        print("-" * 74)
        header = f"{'Model':<18} {'Users':>6} {f'P@{top_k}':>8} {f'R@{top_k}':>8} {f'NDCG@{top_k}':>9} {'Coverage%':>10}"
        print(header)
        print("-" * 74)
        for r in results:
            print(
                f"{r['model']:<18} {r['users']:>6} {r[f'P@{top_k}']:>8.4f} "
                f"{r[f'R@{top_k}']:>8.4f} {r[f'NDCG@{top_k}']:>9.4f} {r['Coverage%']:>9.2f}%"
            )
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Leakage-free offline RecSys benchmark")
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--alpha", type=float, default=0.65)
    parser.add_argument("--train-ratio", type=float, default=0.8)
    args = parser.parse_args()
    run_benchmark(top_k=args.top_k, alpha=args.alpha, train_ratio=args.train_ratio)
