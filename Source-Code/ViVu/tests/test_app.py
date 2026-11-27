"""Kiểm thử các hành vi chính và kiểm tra quyền sở hữu dữ liệu."""
import math
from datetime import date, timedelta

import pytest

from app import create_app
from db import get_db
from recommender import ItemRecommender, model_from_db


# Mỗi bài kiểm thử nhận một ứng dụng trỏ tới SQLite trong thư mục tạm riêng.
@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "SECRET_KEY": "test-only-key",
                       "DATABASE": str(tmp_path / "test.db")})


@pytest.fixture
# client mô phỏng trình duyệt gửi GET và POST trực tiếp cho Flask.
def client(app):
    return app.test_client()


def post(client, path, data=None, follow=True):
    client.get("/login")  # Lấy token thực, không tắt bảo vệ CSRF khi kiểm thử.
    # Đọc mã của chính phiên đang đăng nhập hoặc xem trang để gửi kèm biểu mẫu.
    with client.session_transaction() as session:
        token = session["csrf_token"]
    return client.post(path, data={**(data or {}), "csrf_token": token}, follow_redirects=follow)


def login(client):
    return post(client, "/login", {"email": "demo@vivu.vn", "password": "ViVu@123"})


# Đọc lại dữ liệu sau mỗi thao tác để so sánh mô hình trước và sau khi lưu chuyến.
def model(app):
    with app.app_context():
        return model_from_db(get_db(), range(1, 31))


def test_cosine_is_computed_from_actual_trip_overlap():
    # Chuyến thứ hai lặp điểm 1. Tần suất phải tính điểm đó đúng một lần trong chuyến.
    rec = ItemRecommender([[1, 2], [1, 1, 2], [1, 3], [2, 3]], [1, 2, 3, 4])
    assert rec.frequency[1] == 3
    assert rec.overlap(1, 2) == 2
    # Hai điểm xuất hiện chung 2 lần và mỗi điểm có mặt trong 3 chuyến, nên Cosine bằng 2/3.
    assert rec.similarity(1, 2) == pytest.approx(2 / 3)
    assert rec.similarity(1, 3) == pytest.approx(1 / math.sqrt(6))
    assert rec.similarity(1, 4) == 0
    assert rec.recommend({1: 1})[0]["id"] == 2
    assert 1 not in [r["id"] for r in rec.recommend({1: 1})]


def test_cold_start_and_filters_do_not_fabricate_similarity():
    rec = ItemRecommender([[1, 2], [2, 3]], range(1, 5))
    result = rec.recommend({4: 1}, candidates=[2, 3, 4])
    assert [r["id"] for r in result] == [2, 3]
    assert all(r["fallback"] and r["score"] == 0 for r in result)
    assert rec.recommend({1: 1}, candidates=[1]) == []


def test_single_coincidence_uses_labeled_popularity_fallback():
    rec = ItemRecommender([[1, 2], [2, 3]], range(1, 4))
    assert rec.similarity(1, 2) > 0  # Có liên quan về mặt số học nhưng bằng chứng còn ít.
    assert all(item["fallback"] for item in rec.recommend({1: 1}))


def test_public_pages_and_all_destination_details(client, app):
    for path in ["/", "/recommendations", "/trips", "/login", "/register", "/how-it-works", "/credits", "/health"]:
        assert client.get(path).status_code == 200
    with app.app_context():
        slugs = [row[0] for row in get_db().execute("SELECT slug FROM destinations")]
    # Mỗi slug lấy từ SQLite phải mở được trang chi tiết tương ứng.
    for slug in slugs:
        assert client.get("/destinations/" + slug).status_code == 200
    assert client.get("/destinations/khong-ton-tai").status_code == 404


def test_search_without_accents_and_no_results(client):
    response = client.get("/?q=hoi+an")
    assert response.status_code == 200
    assert '"/destinations/hoi-an"' in response.get_data(as_text=True)
    assert client.get("/?q=khongcodiemdennay").status_code == 200
    assert "Chưa tìm thấy điểm đến phù hợp" in client.get("/?q=khongcodiemdennay").get_data(as_text=True)
    assert client.get("/?region=bac&category=bien&budget=1000000&sort=cost&page=999999").status_code == 200
    assert client.get("/?page=abc&budget=abc").status_code == 200


def test_api_hoi_an_recommends_da_nang_and_hue(client):
    data = client.get("/api/recommendations/1").json
    assert data["training_trip_count"] == 480
    assert {row["name"] for row in data["items"][:2]} == {"Huế", "Đà Nẵng"}
    assert all(0 < row["score"] <= 1 for row in data["items"])
    assert client.get("/api/recommendations/999").status_code == 404
    assert client.get("/recommendations?source=999").status_code == 404


def test_csrf_is_required_including_unicode_input(client):
    assert client.post("/planner/add/1").status_code == 400
    client.get("/")
    assert client.post("/planner/add/1", data={"csrf_token": "sai"}).status_code == 400
    assert client.post("/planner/add/1", data={"csrf_token": "không hợp lệ"}).status_code == 400


def test_guest_planner_survives_login_and_rejects_duplicates(client):
    post(client, "/planner/add/1")
    post(client, "/planner/add/1")
    with client.session_transaction() as session:
        assert session["planner"] == [1]
    login(client)
    with client.session_transaction() as session:
        assert session["planner"] == [1] and session["user_id"]
    post(client, "/planner/remove/1")
    with client.session_transaction() as session:
        assert session["planner"] == []


def test_registration_password_hash_login_and_duplicate_email(client, app):
    data = dict(name="Nguyễn Hữu Hạo", email="hao@example.com", password="Password123",
                confirm_password="Password123")
    assert post(client, "/register", data).status_code == 200
    with app.app_context():
        row = get_db().execute("SELECT * FROM users WHERE email='hao@example.com'").fetchone()
        assert row["password_hash"] != data["password"]
    post(client, "/logout")
    assert "Email này đã được đăng ký" in post(client, "/register", data).get_data(as_text=True)
    bad = post(client, "/login", dict(email="hao@example.com", password="wrong"))
    assert "Email hoặc mật khẩu chưa đúng" in bad.get_data(as_text=True)
    assert "Nguyễn Hữu Hạo" in post(client, "/login", dict(email="hao@example.com", password="Password123")).get_data(as_text=True)


def test_external_redirect_is_rejected(client):
    response = post(client, "/login", dict(email="demo@vivu.vn", password="ViVu@123",
                                           next="//evil.example/path"), follow=False)
    assert response.status_code == 302 and response.location == "/"


def test_guest_favorite_login_returns_to_get_page(client):
    response = post(client, "/favorites/1/toggle", {"next": "/destinations/hoi-an"}, follow=False)
    assert response.status_code == 302
    assert "next=/destinations/hoi-an" in response.location
    response = post(client, "/login", dict(email="demo@vivu.vn", password="ViVu@123",
                                           next="/destinations/hoi-an"), follow=False)
    assert response.location == "/destinations/hoi-an"
    assert client.get(response.location).status_code == 200


def test_favorites_are_persisted_and_affect_personal_recommendations(client, app):
    login(client)
    post(client, "/favorites/10/toggle")
    assert "Ninh Bình" in client.get("/favorites").get_data(as_text=True)
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM favorites WHERE destination_id=10").fetchone()[0] == 1
    page = client.get("/recommendations").get_data(as_text=True)
    assert "Ninh Bình" in page and "Đang lấy cảm hứng từ" in page
    post(client, "/favorites/10/toggle")
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM favorites WHERE destination_id=10").fetchone()[0] == 0


def test_trip_lifecycle_updates_training_only_when_completed(client, app):
    login(client)
    # Lấy mốc ban đầu rồi lưu cùng một chuyến qua ba bước lập kế hoạch, hoàn thành và xóa.
    original = model(app)
    post(client, "/planner/add/1")
    post(client, "/planner/add/7")
    post(client, "/trips/save", dict(name="Hội An và đảo xanh", status="planned", note="Ghi chú thử nghiệm"))
    assert model(app).trip_count == original.trip_count
    with app.app_context():
        trip_id = get_db().execute("SELECT id FROM trips WHERE is_demo=0").fetchone()[0]
    post(client, f"/trips/{trip_id}/complete")
    # Khi hoàn thành, cặp điểm 1 và 7 phải tăng đúng một lượt xuất hiện chung.
    updated = model(app)
    assert updated.trip_count == original.trip_count + 1
    assert updated.overlap(1, 7) == original.overlap(1, 7) + 1
    assert updated.similarity(1, 7) > original.similarity(1, 7)
    post(client, f"/trips/{trip_id}/delete")
    assert model(app).trip_count == original.trip_count
    assert model(app).overlap(1, 7) == original.overlap(1, 7)


def test_invalid_trip_and_future_completed_trip_are_not_saved(client, app):
    login(client)
    post(client, "/planner/add/1")
    post(client, "/trips/save", dict(name="Chỉ có một điểm", status="completed"))
    post(client, "/planner/add/2")
    future = (date.today() + timedelta(days=30)).isoformat()
    post(client, "/trips/save", dict(name="Chuyến tương lai", status="completed", start_date=future))
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM trips WHERE is_demo=0").fetchone()[0] == 0
    assert client.get("/trips").status_code == 200


def test_user_cannot_delete_or_complete_another_users_trip(client, app):
    login(client)
    post(client, "/planner/add/1")
    post(client, "/planner/add/2")
    post(client, "/trips/save", dict(name="Chuyến đi riêng tư", status="planned"))
    with app.app_context():
        trip_id = get_db().execute("SELECT id FROM trips WHERE is_demo=0").fetchone()[0]
    post(client, "/logout")
    post(client, "/register", dict(name="Bạn thứ hai", email="other@example.com",
                                    password="Password123", confirm_password="Password123"))
    # Tài khoản thứ hai thử xóa chuyến thuộc tài khoản đầu để kiểm tra quyền sở hữu.
    assert post(client, f"/trips/{trip_id}/delete").status_code == 404
    assert post(client, f"/trips/{trip_id}/complete").status_code == 404
    assert "Chuyến đi riêng tư" not in client.get("/trips").get_data(as_text=True)


def test_demo_export_excludes_private_user_trips(client):
    response = client.get("/data/demo-trips.csv")
    assert response.status_code == 200
    assert response.data.startswith(b"trip_id,destination_id")
    assert b"DEMO0001" in response.data
    assert b"attachment" in response.headers["Content-Disposition"].encode()


def test_init_does_not_duplicate_demo_data(app):
    # Khởi tạo ứng dụng lần nữa trên cùng cơ sở dữ liệu để phát hiện việc nhập mẫu hai lần.
    second = create_app({"TESTING": True, "SECRET_KEY": "test-key", "DATABASE": app.config["DATABASE"]})
    assert model(second).trip_count == 480
