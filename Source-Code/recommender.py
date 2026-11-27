"""Item-based Collaborative Filtering, viết bằng Python cơ bản.

Không dùng nhãn vùng miền để giả lập kết quả. Tất cả điểm liên quan được
tính từ các tập điểm đến đã cùng xuất hiện trong một chuyến đi.
"""
from collections import Counter, defaultdict  # Đếm lượt xuất hiện và nhóm điểm theo chuyến.
from itertools import combinations  # Tạo các cặp điểm khác nhau trong một chuyến.
from math import sqrt  # Tính mẫu số của công thức Cosine.


class ItemRecommender:
    # Đầu vào gồm các chuyến đi và tập mã điểm đến hợp lệ.
    def __init__(self, trips, destination_ids, min_common=2, min_similarity=0.10):
        self.ids = set(destination_ids)
        # Bỏ cặp quá ít bằng chứng để một chuyến ngẫu nhiên không tạo gợi ý yếu.
        self.min_common = min_common  # Số chuyến chung tối thiểu khi xét một cặp.
        self.min_similarity = min_similarity  # Điểm Cosine tối thiểu của cặp mạnh nhất.
        self.frequency = Counter()  # N(A): số chuyến có địa điểm A.
        self.cooccurrence = Counter()  # N(A,B): số chuyến có cả A và B.
        self.trip_count = 0
        for trip in trips:
            items = set(trip) & self.ids  # Một địa điểm chỉ được tính một lần/chuyến.
            # Cần ít nhất hai điểm hợp lệ để ghi nhận một cặp đi cùng nhau.
            if len(items) < 2:
                continue
            self.trip_count += 1
            self.frequency.update(items)
            # Sắp xếp mã trước khi tạo cặp để (A, B) và (B, A) dùng cùng một khóa.
            self.cooccurrence.update(combinations(sorted(items), 2))

    def overlap(self, a, b):
        # Tra số chuyến có cả hai điểm. Counter mặc định trả 0 cho cặp chưa xuất hiện.
        return self.cooccurrence[tuple(sorted((a, b)))] if a != b else 0

    def similarity(self, a, b):
        # Cosine giữa hai cột nhị phân trong ma trận Chuyến đi × Điểm đến.
        # Ví dụ: 80 chuyến có A, 100 chuyến có B, 60 chuyến có cả hai.
        # sim(A,B) = 60 / sqrt(80 * 100) ≈ 0.671.
        # Mẫu số chuẩn hóa theo tần suất của hai điểm. Mẫu số bằng 0 cho điểm 0.
        denominator = sqrt(self.frequency[a] * self.frequency[b])
        return self.overlap(a, b) / denominator if denominator else 0.0

    def recommend(self, seeds, limit=6, candidates=None):
        # seeds = {destination_id: trọng_số_quan_tâm}. Không gợi ý lại điểm đã chọn.
        seeds = {int(k): float(v) for k, v in seeds.items() if int(k) in self.ids and v > 0}
        candidate_ids = (set(candidates) if candidates is not None else self.ids) - set(seeds)
        results = []
        total_weight = sum(seeds.values()) or 1  # Dùng 1 để tránh chia cho 0 khi chưa có đầu vào.
        for candidate in candidate_ids:
            # Chỉ xét các cặp đủ số chuyến chung khi chọn điểm làm lý do gợi ý.
            links = [(self.similarity(seed, candidate), seed) for seed in seeds
                     if self.overlap(seed, candidate) >= self.min_common]
            strongest_score, strongest_seed = max(links, default=(0.0, None))
            # Điểm xếp hạng là trung bình Cosine có trọng số từ mọi điểm đầu vào.
            score = sum(self.similarity(seed, candidate) * weight
                        for seed, weight in seeds.items()) / total_weight
            # Giữ ứng viên có điểm dương và có ít nhất một cặp đạt ngưỡng Cosine.
            if score > 0 and strongest_score >= self.min_similarity:
                results.append({
                    "id": candidate, "score": score, "source_id": strongest_seed,
                    "overlap": self.overlap(strongest_seed, candidate), "fallback": False,
                    "frequency": self.frequency[candidate],
                })
        # Xếp điểm cao trước, rồi đến số chuyến chung và mã điểm đến để phá hòa.
        results.sort(key=lambda r: (-r["score"], -r["overlap"], r["id"]))
        if not results:
            # Chưa có lịch sử/cặp đạt ngưỡng: dùng phổ biến và ghi rõ lý do.
            for candidate in sorted(candidate_ids, key=lambda i: (-self.frequency[i], i)):
                results.append({"id": candidate, "score": 0.0, "source_id": None,
                                "overlap": 0, "fallback": True,
                                "frequency": self.frequency[candidate]})
        return results[:limit]  # Trả tối đa limit mục cho trang hoặc API gọi hàm.


def model_from_db(connection, destination_ids):
    # Chỉ học từ chuyến đã hoàn thành. Chuyến đang lên kế hoạch chưa được dùng để học.
    trips = defaultdict(list)
    rows = connection.execute("""
        SELECT ti.trip_id, ti.destination_id FROM trip_items ti
        JOIN trips t ON t.id = ti.trip_id WHERE t.status = 'completed'
        ORDER BY ti.trip_id, ti.position
    """)
    # Gom các dòng theo mã chuyến để đưa danh sách điểm đến vào bộ gợi ý.
    for row in rows:
        trips[row["trip_id"]].append(row["destination_id"])
    # Bộ dữ liệu nhỏ nên tính lại trực tiếp để thêm/xóa chuyến có hiệu lực ngay.
    return ItemRecommender(trips.values(), destination_ids)
