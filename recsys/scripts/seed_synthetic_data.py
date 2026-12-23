"""
Script sinh tập dữ liệu huấn luyện mẫu (Synthetic Offline Datasets) cho RecSys BookRunner.
Theo kiến trúc Clean Architecture:
- Dữ liệu giả lập được lưu vào file offline (data/synthetic_interactions.json & data/synthetic_baskets.json).
- HOÀN TOÀN KHÔNG CHÈN tài khoản ảo vào bảng 'users'.
- HOÀN TOÀN KHÔNG CHÈN đơn hàng rác vào bảng 'orders'.
- Giữ cơ sở dữ liệu MariaDB/MySQL sạch 100% cho Dashboard Admin.
- Chỉ sinh tương tác cho Virtual Persona Users (ID 10001..), không trộn dữ liệu giả vào user thật.
"""
import argparse
import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal
from app.models.book import Book, Category

# =====================================================================
# CẤU HÌNH 7 PERSONA CLUSTERS
# =====================================================================
PERSONA_CLUSTERS = [
    {
        "name": "Cluster 1: Developer / Tech",
        "preferred_slugs": ["lap-trinh-cntt"],
        "secondary_slugs": ["khoa-hoc-doi-song", "ky-nang-song"],
        "weight": 15,
        "behavior": {
            "view_range": (1, 3),
            "cart_prob": 0.40,
            "buy_prob": 0.25,
            "rate_prob": 0.50,
        },
    },
    {
        "name": "Cluster 2: Kinh Doanh / Khởi Nghiệp",
        "preferred_slugs": ["kinh-te-khoi-nghiep"],
        "secondary_slugs": ["ky-nang-song", "tam-ly-hoc"],
        "weight": 18,
        "behavior": {
            "view_range": (1, 3),
            "cart_prob": 0.35,
            "buy_prob": 0.22,
            "rate_prob": 0.45,
        },
    },
    {
        "name": "Cluster 3: Văn Học & Tiểu Thuyết",
        "preferred_slugs": ["van-hoc-tieu-thuyet"],
        "secondary_slugs": ["tam-ly-hoc", "thieu-nhi"],
        "weight": 22,
        "behavior": {
            "view_range": (1, 4),
            "cart_prob": 0.32,
            "buy_prob": 0.20,
            "rate_prob": 0.55,
        },
    },
    {
        "name": "Cluster 4: Kỹ Năng Sống & Phát Triển Bản Thân",
        "preferred_slugs": ["ky-nang-song"],
        "secondary_slugs": ["tam-ly-hoc", "kinh-te-khoi-nghiep"],
        "weight": 20,
        "behavior": {
            "view_range": (1, 3),
            "cart_prob": 0.38,
            "buy_prob": 0.24,
            "rate_prob": 0.50,
        },
    },
    {
        "name": "Cluster 5: Khoa Học & Đời Sống",
        "preferred_slugs": ["khoa-hoc-doi-song"],
        "secondary_slugs": ["lap-trinh-cntt", "tam-ly-hoc"],
        "weight": 10,
        "behavior": {
            "view_range": (1, 3),
            "cart_prob": 0.35,
            "buy_prob": 0.20,
            "rate_prob": 0.45,
        },
    },
    {
        "name": "Cluster 6: Tâm Lý Học",
        "preferred_slugs": ["tam-ly-hoc"],
        "secondary_slugs": ["ky-nang-song", "van-hoc-tieu-thuyet"],
        "weight": 10,
        "behavior": {
            "view_range": (1, 3),
            "cart_prob": 0.38,
            "buy_prob": 0.22,
            "rate_prob": 0.50,
        },
    },
    {
        "name": "Cluster 7: Thiếu Nhi & Gia Đình",
        "preferred_slugs": ["thieu-nhi"],
        "secondary_slugs": ["van-hoc-tieu-thuyet", "ky-nang-song"],
        "weight": 5,
        "behavior": {
            "view_range": (1, 3),
            "cart_prob": 0.40,
            "buy_prob": 0.25,
            "rate_prob": 0.45,
        },
    },
]

INTERACTION_WEIGHTS = {
    "VIEW": 1.0,
    "ADD_TO_CART": 3.0,
    "BUY": 5.0,
}

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def _clamp_now(dt: datetime, now: datetime) -> datetime:
    return dt if dt <= now else now


def _build_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate clean synthetic RecSys offline datasets.")
    parser.add_argument("--num-users", type=int, default=150, help="Số virtual persona users (mặc định: 150)")
    parser.add_argument(
        "--cold-start-ratio",
        type=float,
        default=0.15,
        help="Tỷ lệ sách để trống không tương tác để test Item Cold-Start (mặc định: 0.15)",
    )
    parser.add_argument("--days", type=int, default=60, help="Khoảng ngày lịch sử tương tác (mặc định: 60)")
    parser.add_argument("--baskets-per-cluster", type=int, default=30, help="Số giỏ hàng FBT mỗi cluster")
    parser.add_argument("--seed", type=int, default=42, help="Random seed để tái lập kết quả")
    return parser.parse_args()


def main():
    args = _build_args()
    random.seed(args.seed)
    now = datetime.now(timezone.utc)

    print("=" * 70)
    print("🌱 BOOKRUNNER SYNTHETIC DATASET GENERATOR (CLEAN ARCHITECTURE)")
    print("=" * 70)
    print(
        f"💡 Tham số: num_users={args.num_users}, cold_start_ratio={args.cold_start_ratio}, "
        f"days={args.days}, seed={args.seed}"
    )

    os.makedirs(DATA_DIR, exist_ok=True)
    db = SessionLocal()

    try:
        # 1. Tải danh sách sách active từ DB
        all_books = db.query(Book).filter(Book.active == True).all()
        if len(all_books) < 2:
            print("❌ Không đủ sách active trong DB (cần ≥ 2)!")
            return

        # Giữ lại 1 nhóm sách mới làm Item Cold-Start (không sinh tương tác)
        cold_start_ratio = max(0.0, min(0.5, args.cold_start_ratio))
        cold_start_count = int(len(all_books) * cold_start_ratio)
        shuffled_books = list(all_books)
        random.shuffle(shuffled_books)
        cold_start_book_ids = {b.id for b in shuffled_books[:cold_start_count]}
        eligible_books = [b for b in all_books if b.id not in cold_start_book_ids]

        categories = {c.id: c.slug for c in db.query(Category).all()}
        books_by_slug: dict[str, list] = {}
        for book in eligible_books:
            slug = categories.get(book.category_id, "unknown")
            books_by_slug.setdefault(slug, []).append(book)

        print(
            f"\n📚 Đã tải {len(all_books)} sách active "
            f"({len(eligible_books)} sách sinh tương tác, {len(cold_start_book_ids)} sách Item Cold-Start)."
        )

        # 2. Sinh Virtual Persona Users (ID từ 10001 -> 10000 + num_users)
        # Phân bổ theo trọng số thực tế thay vì chia đều 1/7
        cluster_weights = [c.get("weight", 1) for c in PERSONA_CLUSTERS]
        chosen_clusters = random.choices(PERSONA_CLUSTERS, weights=cluster_weights, k=max(1, args.num_users))
        virtual_users = [(10000 + i, chosen_clusters[i - 1]) for i in range(1, max(1, args.num_users) + 1)]
        print(f"🎯 Mô phỏng {len(virtual_users)} virtual persona users trên {len(PERSONA_CLUSTERS)} clusters (phân bổ có trọng số).")

        # 3. Sinh tương tác có thứ tự thời gian nhân quả: VIEW → CART → BUY → RATING
        interactions_dataset = []
        for uid, cluster in virtual_users:
            behavior = cluster["behavior"]
            pref_books = []
            for slug in cluster["preferred_slugs"]:
                pref_books.extend(books_by_slug.get(slug, []))
            if not pref_books:
                pref_books = eligible_books

            secondary_books = []
            for slug in cluster.get("secondary_slugs", []):
                secondary_books.extend(books_by_slug.get(slug, []))

            pref_ids = {b.id for b in pref_books}
            secondary_ids = {b.id for b in secondary_books} - pref_ids
            other_books = [b for b in eligible_books if b.id not in pref_ids and b.id not in secondary_ids]

            # Sở thích đa danh mục: 25%-45% danh mục chính + 2-4 sách danh mục phụ + 3-6 sách ngẫu nhiên
            pref_sample_size = max(1, min(len(pref_books), int(round(len(pref_books) * random.uniform(0.25, 0.45)))))
            sec_sample_size = min(len(secondary_books), random.randint(2, 4)) if secondary_books else 0
            other_sample_size = min(len(other_books), random.randint(3, 6)) if other_books else 0

            target_books = (
                random.sample(pref_books, pref_sample_size)
                + (random.sample(secondary_books, sec_sample_size) if sec_sample_size else [])
                + (random.sample(other_books, other_sample_size) if other_sample_size else [])
            )

            for book in target_books:
                is_pref = book.id in pref_ids
                is_sec = book.id in secondary_ids
                view_min, view_max = behavior["view_range"]
                num_views = random.randint(view_min, view_max) if is_pref else (random.randint(1, 2) if is_sec else 1)

                # Mốc thời gian VIEW đầu tiên trong [now - days, now - 1h]
                t_start = now - timedelta(seconds=random.uniform(3600, max(7200, args.days * 86400)))
                last_ts = t_start

                # VIEW (sắp tăng dần)
                for _ in range(num_views):
                    interactions_dataset.append({
                        "user_id": uid,
                        "book_id": book.id,
                        "interaction_type": "VIEW",
                        "weight": INTERACTION_WEIGHTS["VIEW"],
                        "explicit_rating": None,
                        "created_at": last_ts.isoformat(),
                        "is_virtual_user": True,
                    })
                    last_ts = _clamp_now(last_ts + timedelta(minutes=random.randint(10, 720)), now)

                # ADD_TO_CART (sau VIEW)
                cart_prob = behavior["cart_prob"] if is_pref else (0.22 if is_sec else 0.10)
                if random.random() < cart_prob:
                    t_cart = _clamp_now(last_ts + timedelta(minutes=random.randint(5, 2880)), now)
                    interactions_dataset.append({
                        "user_id": uid,
                        "book_id": book.id,
                        "interaction_type": "ADD_TO_CART",
                        "weight": INTERACTION_WEIGHTS["ADD_TO_CART"],
                        "explicit_rating": None,
                        "created_at": t_cart.isoformat(),
                        "is_virtual_user": True,
                    })
                    last_ts = t_cart

                # BUY (tối đa 1 lần / user / book, sau VIEW/CART)
                buy_prob = behavior["buy_prob"] if is_pref else (0.10 if is_sec else 0.04)
                if random.random() < buy_prob:
                    t_buy = _clamp_now(last_ts + timedelta(minutes=random.randint(5, 4320)), now)
                    interactions_dataset.append({
                        "user_id": uid,
                        "book_id": book.id,
                        "interaction_type": "BUY",
                        "weight": INTERACTION_WEIGHTS["BUY"],
                        "explicit_rating": None,
                        "created_at": t_buy.isoformat(),
                        "is_virtual_user": True,
                    })
                    last_ts = t_buy

                    # RATING (chỉ khi đã BUY, xảy ra sau BUY)
                    if random.random() < behavior["rate_prob"]:
                        rating_val = random.choice([4, 5]) if is_pref else random.choice([2, 3])
                        t_rate = _clamp_now(last_ts + timedelta(hours=random.randint(12, 168)), now)
                        interactions_dataset.append({
                            "user_id": uid,
                            "book_id": book.id,
                            "interaction_type": "RATING",
                            "weight": float(rating_val),
                            "explicit_rating": rating_val,
                            "created_at": t_rate.isoformat(),
                            "is_virtual_user": True,
                        })

        interactions_dataset.sort(key=lambda r: (r["user_id"], r["created_at"]))
        interactions_file = os.path.join(DATA_DIR, "synthetic_interactions.json")
        with open(interactions_file, "w", encoding="utf-8") as f:
            json.dump(interactions_dataset, f, ensure_ascii=False, indent=2)

        avg_per_user = len(interactions_dataset) / max(1, len(virtual_users))
        print(f"💾 Đã lưu {len(interactions_dataset)} tương tác (~{avg_per_user:.1f}/user) vào:")
        print(f"   -> {interactions_file}")

        # 4. Sinh giỏ hàng mẫu (Baskets) cho Co-Purchase FBT (trên sách eligible)
        baskets_dataset = []
        basket_id = 1
        for cluster in PERSONA_CLUSTERS:
            pref_books = []
            for slug in cluster["preferred_slugs"]:
                pref_books.extend(books_by_slug.get(slug, []))
            if len(pref_books) < 2:
                continue

            for _ in range(max(0, args.baskets_per_cluster)):
                basket_size = min(len(pref_books), random.randint(2, 4))
                chosen = random.sample(pref_books, basket_size)
                baskets_dataset.append({
                    "basket_id": f"BASKET-{basket_id:04d}",
                    "cluster": cluster["name"],
                    "book_ids": [b.id for b in chosen],
                })
                basket_id += 1

        baskets_file = os.path.join(DATA_DIR, "synthetic_baskets.json")
        with open(baskets_file, "w", encoding="utf-8") as f:
            json.dump(baskets_dataset, f, ensure_ascii=False, indent=2)

        print(f"💾 Đã lưu {len(baskets_dataset)} giỏ hàng mẫu vào:")
        print(f"   -> {baskets_file}")
        print("\n" + "=" * 70)
        print("🎉 XUẤT DATASET HOÀN TẤT (DB sạch 100%, không trộn dữ liệu giả vào user thật)")
        print("=" * 70)

    except Exception as e:
        print(f"\n❌ LỖI KHI XUẤT DATASET: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()


if __name__ == "__main__":
    main()
