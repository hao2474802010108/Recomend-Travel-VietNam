"""Đánh giá gợi ý bằng cách chia THEO CHUYẾN, không trộn các dòng cùng chuyến.

Chạy: python evaluate.py --k 5
Kết quả trên dữ liệu mô phỏng chỉ để kiểm tra phương pháp, không phản ánh thị trường.
"""
import argparse  # Đọc tham số --k từ Terminal.
import csv  # Đọc từng lượt chọn điểm đến của chuyến mẫu.
import json  # Đọc danh mục và xuất báo cáo đánh giá.
import random  # Chia dữ liệu, giấu một điểm và tạo mốc so sánh ngẫu nhiên.
from collections import defaultdict  # Tạo sẵn tập điểm cho mỗi mã chuyến mới.
from pathlib import Path

from recommender import ItemRecommender


def evaluate(k=5):
    # Đọc các điểm trong từng chuyến và danh mục điểm dùng làm ứng viên gợi ý.
    root = Path(__file__).resolve().parent
    groups = defaultdict(set)
    with (root / "data/trips.csv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            groups[row["trip_id"]].add(int(row["destination_id"]))
    ids = [d["id"] for d in json.loads((root / "data/destinations.json").read_text(encoding="utf-8"))]
    # Cố định hạt giống rồi chia mã chuyến theo tỷ lệ 80/20 để tái lập kết quả.
    rng = random.Random(2026)
    trip_ids = sorted(groups)
    rng.shuffle(trip_ids)
    split = int(len(trip_ids) * 0.8)  # Vị trí ngăn giữa tập huấn luyện và kiểm thử.
    training = [groups[i] for i in trip_ids[:split]]
    testing = [groups[i] for i in trip_ids[split:] if len(groups[i]) >= 2]
    # Tính tần suất và Cosine từ phần huấn luyện. Phần kiểm thử dùng để chấm.
    model = ItemRecommender(training, ids)
    hits = {"item_based_cosine": 0, "popular": 0, "random": 0}
    # Mô phỏng việc dự đoán điểm tiếp theo bằng một chuyến kiểm thử có sẵn.
    for trip in testing:
        target = rng.choice(sorted(trip))  # Điểm bị giấu để đối chiếu kết quả.
        seeds = trip - {target}  # Đưa các điểm còn lại vào bộ gợi ý.
        available = sorted(set(ids) - seeds)
        ranked = model.recommend({i: 1 for i in seeds}, limit=k)
        # Hai mốc so sánh là danh sách phổ biến trong tập huấn luyện và chọn ngẫu nhiên.
        popular = sorted(available, key=lambda i: (-model.frequency[i], i))[:k]
        random_items = rng.sample(available, min(k, len(available)))
        predictions = {"item_based_cosine": [r["id"] for r in ranked],
                       "popular": popular, "random": random_items}
        for name, prediction in predictions.items():
            # Mỗi chuyến đóng góp một lượt trúng nếu tìm lại được điểm đã giấu.
            hits[name] += int(target in prediction)
    # Hit Rate chia lượt trúng cho số chuyến. Precision còn chia thêm K.
    results = {name: {f"hit_rate@{k}": round(value/len(testing),4),
                      f"precision@{k}": round(value/(len(testing)*k),4)}
               for name,value in hits.items()}
    return {"dataset": "synthetic_demo", "random_seed": 2026,
            "training_trips": len(training), "test_trips": len(testing),
            "held_out_items_per_test_trip": 1, "k": k, "results": results,
            "note": "Một điểm bị giấu/chuyến: Recall@K bằng Hit Rate@K. Không dùng chuyến test để tính Cosine."}


if __name__ == "__main__":
    # Đọc số kết quả cần đánh giá và in báo cáo JSON ra Terminal.
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.k <= 20:
        parser.error("K cần từ 1 đến 20.")
    print(json.dumps(evaluate(args.k), ensure_ascii=False, indent=2))
