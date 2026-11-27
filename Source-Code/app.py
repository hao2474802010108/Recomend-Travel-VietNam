"""Vi Vu Việt Nam — chạy bằng lệnh: python app.py.

#1 Tạo Flask và SQLite.
#2 Đọc dữ liệu chuyến đi, tính độ liên quan giữa các điểm đến.
#3 Tìm kiếm, hiển thị gợi ý, tài khoản, yêu thích và quản lý chuyến đi.
"""
# File này nhận yêu cầu từ trình duyệt, đọc dữ liệu và trả trang HTML hoặc JSON.
import hmac  # So sánh mã bảo vệ biểu mẫu theo cách tránh lộ thông tin qua thời gian xử lý.
import json
import math
import os
import re
import secrets  # Sinh khóa phiên và mã bảo vệ biểu mẫu ngẫu nhiên.
import sqlite3
import unicodedata
from datetime import date, timedelta
from functools import wraps  # Giữ tên gốc của route khi bọc hàm bằng @login_required.
from pathlib import Path
from urllib.parse import quote, urlsplit

from flask import (Flask, Response, abort, flash, g, jsonify, redirect,
                   render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from db import close_db, destinations, get_db, init_db  # Quản lý kết nối và đọc dữ liệu SQLite.
from recommender import model_from_db  # Xây mô hình để tính và xếp hạng các gợi ý.

# Mỗi mã bên trái được dùng để lọc dữ liệu. Giao diện hiện tên tiếng ViPython: Select Interpreterệt bên phải.
REGIONS = {"bac": "Miền Bắc", "trung": "Miền Trung", "nam": "Miền Nam"}
CATEGORIES = {"bien": "Biển & đảo", "nui": "Núi & cao nguyên", "di-san": "Văn hóa & di sản",
              "do-thi": "Đô thị", "sinh-thai": "Thiên nhiên"}


def normalized(text):
    # Tìm 'hoi an' vẫn ra 'Hội An', 'da lat' vẫn ra 'Đà Lạt'.
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    # Sau khi tách dấu khỏi chữ cái, bỏ các ký tự dấu để so sánh từ khóa.
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def create_app(test_config=None):
    # Khởi tạo Flask và đăng ký các đường dẫn trước khi ứng dụng nhận yêu cầu.
    app = Flask(__name__, instance_relative_config=True)
    # Thư mục instance giữ cơ sở dữ liệu và khóa ký cookie phiên trên máy chạy app.
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    secret_path = Path(app.instance_path) / ".secret_key"
    if not os.environ.get("SECRET_KEY") and not secret_path.exists():
        try:
            with secret_path.open("x", encoding="utf-8") as file:
                file.write(secrets.token_hex(32))
            secret_path.chmod(0o600)
        except FileExistsError:
            pass
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secret_path.read_text(encoding="utf-8"),
        DATABASE=str(Path(app.instance_path) / "vivu.db"),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(days=7),
        MAX_CONTENT_LENGTH=1024 * 1024, CSRF_ENABLED=True, DEMO_USER_ENABLED=True,
    )
    if test_config:
        app.config.update(test_config)
    # Flask gọi close_db để đóng kết nối SQLite khi kết thúc ngữ cảnh ứng dụng.
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()

    # Các hàm dưới đây chuẩn bị phiên, kiểm tra biểu mẫu và xử lý phản hồi.
    def csrf_token():
        # Gắn một mã với phiên để kiểm tra biểu mẫu gửi về từ cùng phiên đó.
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        return session["csrf_token"]

    def safe_next(default="home"):
        # Chỉ cho redirect nội bộ, chặn URL bên ngoài và dạng //evil.example.
        target = request.form.get("next") or request.args.get("next") or ""
        try:
            parts = urlsplit(target)
        except ValueError:
            return url_for(default)
        if (target.startswith("/") and not target.startswith("//")
                and not parts.netloc and not parts.scheme and "\\" not in target
                and not any(ord(c) < 32 for c in target)):
            return target
        return url_for(default)

    # Đặt @login_required trên các hàm cần người dùng đăng nhập trước khi gọi.
    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Đăng nhập để lưu lựa chọn của bạn nhé.", "info")
                # Sau đăng nhập phải quay lại trang GET, không mở lại endpoint POST.
                next_path = request.full_path.rstrip("?") if request.method == "GET" else safe_next("trips")
                return redirect(url_for("login", next=next_path))
            return view(*args, **kwargs)
        return wrapped

    @app.before_request
    def prepare_request():
        # Cookie phiên giữ ID tài khoản. g.user giữ thông tin đọc từ SQLite cho yêu cầu hiện tại.
        g.user = None
        if session.get("user_id"):
            g.user = get_db().execute("SELECT id,name,email FROM users WHERE id=?",
                                      (session["user_id"],)).fetchone()
        # Tất cả thao tác thay đổi dữ liệu đều dùng POST + CSRF token.
        if request.method == "POST" and app.config["CSRF_ENABLED"]:
            # Mã gửi từ biểu mẫu phải khớp với mã mà ứng dụng đã lưu trong phiên.
            expected = session.get("csrf_token", "")
            actual = request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(expected.encode(), actual.encode()):
                abort(400, description="Phiên biểu mẫu đã hết hạn. Tải lại trang rồi thử lại.")

    @app.after_request
    def security_headers(response):
        # Các header hướng dẫn trình duyệt xử lý nội dung và tài nguyên của trang.
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' data:; style-src 'self'; "
            "script-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'"
        )
        if g.get("user"):
            # Yêu cầu trình duyệt tránh lưu các trang có nội dung riêng của tài khoản.
            response.headers["Cache-Control"] = "private, no-store"
        return response

    @app.context_processor
    def shared_context():
        # Jinja nhận các biến chung này khi Flask dựng trang HTML.
        favorite_ids = set()
        if g.user:
            favorite_ids = {r[0] for r in get_db().execute(
                "SELECT destination_id FROM favorites WHERE user_id=?", (g.user["id"],))}
        return dict(regions=REGIONS, categories=CATEGORIES, csrf_token=csrf_token,
                    favorite_ids=favorite_ids, planner_count=len(session.get("planner", [])),
                    current_year=date.today().year)

    # Hai bộ lọc Jinja đổi số tiền thành dạng như 500.000đ và 500k.
    @app.template_filter("money")
    def money(value):
        return f"{int(value):,}".replace(",", ".") + "đ"

    @app.template_filter("compact_money")
    def compact_money(value):
        return f"{int(value)//1000}k"

    # Các hàm lấy danh mục, tính gợi ý và chuẩn bị dữ liệu cho các trang điểm đến.
    def catalog_and_model():
        catalog = destinations()
        # Lập bảng tra theo ID và xây lại mô hình từ các chuyến đã hoàn thành.
        by_id = {d["id"]: d for d in catalog}
        model = model_from_db(get_db(), by_id)
        return catalog, by_id, model

    def enrich(recommendations, by_id):
        # Ghép điểm tương đồng với tên, ảnh và thông tin của địa điểm để hiển thị.
        output = []
        for rec in recommendations:
            source = by_id.get(rec["source_id"])
            output.append({**by_id[rec["id"]], "recommendation": rec,
                           "source_name": source["name"] if source else ""})
        return output

    def filter_catalog(catalog):
        # Đọc các bộ lọc từ URL và dùng cùng một cách lọc cho trang chủ lẫn trang gợi ý.
        q = request.args.get("q", "").strip()[:100]
        region = request.args.get("region", "")
        category = request.args.get("category", "")
        budget = request.args.get("budget", "")
        max_budget = int(budget) if budget in {"500000", "1000000", "1500000"} else None
        filtered = [d for d in catalog if
                    (not q or normalized(q) in normalized(" ".join(
                        [d["name"], d["subtitle"], d["description"], " ".join(d["highlights"])])))
                    and (region not in REGIONS or d["region"] == region)
                    and (category not in CATEGORIES or d["category"] == category)
                    and (max_budget is None or d["cost_min"] <= max_budget)]
        return filtered, dict(q=q, region=region, category=category, budget=budget,
                              sort=request.args.get("sort", "popular"))

    @app.route("/")
    def home():
        catalog, by_id, model = catalog_and_model()
        filtered, filters = filter_catalog(catalog)
        # Chọn thứ tự kết quả. Mức phổ biến là số chuyến đã hoàn thành có điểm đến đó.
        if filters["sort"] == "cost":
            filtered.sort(key=lambda d: (d["cost_min"], d["id"]))
        elif filters["sort"] == "name":
            filtered.sort(key=lambda d: normalized(d["name"]))
        else:
            filtered.sort(key=lambda d: (-model.frequency[d["id"]], d["id"]))
        # Mỗi trang có tối đa 9 kết quả. Ép số trang vào khoảng hợp lệ.
        total = len(filtered)
        total_pages = max(1, math.ceil(total / 9))
        page = min(max(request.args.get("page", 1, type=int), 1), total_pages)
        # Đưa các bộ lọc hiện tại vào liên kết để chúng còn hiệu lực khi bấm sang trang khác.
        params = {k: v for k, v in filters.items() if v}
        page_links = [(i, url_for("home", **params, page=i) + "#destinations")
                      for i in range(1, total_pages + 1)]
        category_links = [("", "Tất cả", url_for("home", **{**params, "category": ""}) + "#destinations")]
        category_links += [(k, v, url_for("home", **{**params, "category": k}) + "#destinations")
                           for k, v in CATEGORIES.items()]
        return render_template("home.html", active="home", destinations=filtered[(page-1)*9:page*9],
                               total=total, filters=filters, page=page, page_links=page_links,
                               category_links=category_links, model=model, catalog_count=len(catalog),
                               featured=enrich(model.recommend({1: 1}, limit=3), by_id))

    @app.route("/destinations/<slug>")
    def detail(slug):
        # slug là tên ngắn trong URL, ví dụ hoi-an. Dùng ID tìm được để lấy gợi ý liên quan.
        catalog, by_id, model = catalog_and_model()
        destination = next((d for d in catalog if d["slug"] == slug), None)
        if not destination:
            abort(404)
        recs = model.recommend({destination["id"]: 1}, limit=3)
        return render_template("detail.html", active="home", destination=destination, model=model,
                               related=enrich(recs, by_id),
                               map_url="https://www.google.com/maps/search/?api=1&query=" +
                                       quote(destination["name"] + ", Việt Nam"))

    @app.route("/recommendations")
    def recommendations():
        catalog, by_id, model = catalog_and_model()
        # seeds ánh xạ ID điểm tham chiếu sang trọng số khi tính gợi ý.
        seeds = {}
        source = request.args.get("source", type=int)
        if source is not None and source not in by_id:
            abort(404)
        if source:
            # Khi người dùng chọn một điểm, mô hình chỉ lấy điểm đó làm đầu vào.
            seeds[source] = 1
            mode = "selected"
        else:
            mode = "personal"
            if g.user:
                # Với tài khoản đã đăng nhập, lấy thêm các điểm yêu thích và các nơi đã đi.
                for row in get_db().execute("SELECT destination_id FROM favorites WHERE user_id=?",
                                            (g.user["id"],)):
                    seeds[row[0]] = 2  # Yêu thích thể hiện quan tâm mạnh hơn.
                for row in get_db().execute("""SELECT DISTINCT ti.destination_id FROM trip_items ti
                    JOIN trips t ON t.id=ti.trip_id WHERE t.user_id=? AND t.status='completed'""",
                                            (g.user["id"],)):
                    seeds[row[0]] = max(seeds.get(row[0], 0), 1)  # Nơi đã đi có trọng số 1.
            # Các điểm trong bản nháp cũng có trọng số 1. Một điểm trùng chỉ giữ trọng số lớn nhất.
            for dest_id in session.get("planner", []):
                if dest_id in by_id:
                    seeds[dest_id] = max(seeds.get(dest_id, 0), 1)
            if not seeds:
                # Người chưa có lựa chọn bắt đầu với Hội An, có ID là 1 trong dữ liệu mẫu.
                mode = "starter"
                seeds = {1: 1}
        candidate_catalog, filters = filter_catalog(catalog)
        result = enrich(model.recommend(seeds, limit=12,
                                        candidates=[d["id"] for d in candidate_catalog]), by_id)
        return render_template("recommendations.html", active="recommendations", catalog=catalog,
                               recommendations=result, sources=[by_id[i] for i in seeds],
                               selected_source=source, mode=mode, model=model, filters=filters)

    # Điểm yêu thích được lưu trong SQLite theo ID tài khoản.
    @app.route("/favorites")
    @login_required
    def favorites():
        ids = {r[0] for r in get_db().execute("SELECT destination_id FROM favorites WHERE user_id=?",
                                            (g.user["id"],))}
        return render_template("favorites.html", active="favorites",
                               destinations=[d for d in destinations() if d["id"] in ids])

    @app.post("/favorites/<int:destination_id>/toggle")
    @login_required
    def toggle_favorite(destination_id):
        db = get_db()
        if not db.execute("SELECT 1 FROM destinations WHERE id=?", (destination_id,)).fetchone():
            abort(404)
        exists = db.execute("SELECT 1 FROM favorites WHERE user_id=? AND destination_id=?",
                            (g.user["id"], destination_id)).fetchone()
        # Nút yêu thích dùng để thêm điểm mới hoặc bỏ điểm đã lưu.
        with db:
            if exists:
                db.execute("DELETE FROM favorites WHERE user_id=? AND destination_id=?",
                           (g.user["id"], destination_id))
            else:
                db.execute("INSERT INTO favorites(user_id,destination_id) VALUES (?,?)",
                           (g.user["id"], destination_id))
        flash("Đã bỏ lưu điểm đến." if exists else "Đã thêm vào điểm đến yêu thích.", "success")
        return redirect(safe_next())

    # Bản nháp nằm trong phiên trình duyệt. Các chuyến đã lưu nằm trong SQLite.
    @app.route("/trips")
    def trips():
        by_id = {d["id"]: d for d in destinations()}
        draft = [by_id[i] for i in session.get("planner", []) if i in by_id]
        saved = []
        if g.user:
            # Lấy chuyến của tài khoản đang đăng nhập rồi ghép điểm đến theo thứ tự đã lưu.
            for row in get_db().execute("SELECT * FROM trips WHERE user_id=? ORDER BY id DESC",
                                        (g.user["id"],)):
                item = dict(row)
                ids = [r[0] for r in get_db().execute(
                    "SELECT destination_id FROM trip_items WHERE trip_id=? ORDER BY position", (row["id"],))]
                item["destinations"] = [by_id[i] for i in ids]
                saved.append(item)
        # Chi phí tham khảo lấy đơn giá mỗi nơi nhân số ngày gợi ý ở nơi đó rồi cộng lại.
        return render_template("trips.html", active="trips", draft=draft, saved_trips=saved,
                               cost_min=sum(d["cost_min"] * d["days"] for d in draft),
                               cost_max=sum(d["cost_max"] * d["days"] for d in draft),
                               total_days=sum(d["days"] for d in draft), today=date.today().isoformat())

    @app.post("/planner/add/<int:destination_id>")
    def planner_add(destination_id):
        if not get_db().execute("SELECT 1 FROM destinations WHERE id=?", (destination_id,)).fetchone():
            abort(404)
        planner = list(session.get("planner", []))
        if destination_id in planner:
            flash("Điểm đến này đã có trong chuyến đi của bạn.", "info")
        elif len(planner) >= 10:
            flash("Mỗi chuyến đi có tối đa 10 điểm đến.", "error")
        else:
            # Gán lại danh sách để Flask ghi phiên sau khi thêm điểm mới.
            planner.append(destination_id)
            session["planner"] = planner
            flash("Đã thêm điểm đến vào chuyến đi.", "success")
        return redirect(safe_next("trips"))

    @app.post("/planner/remove/<int:destination_id>")
    def planner_remove(destination_id):
        session["planner"] = [i for i in session.get("planner", []) if i != destination_id]
        flash("Đã xóa điểm đến khỏi bản nháp.", "success")
        return redirect(url_for("trips"))

    @app.post("/trips/save")
    @login_required
    def save_trip():
        # Loại ID lặp mà vẫn giữ thứ tự, rồi lấy các trường từ biểu mẫu.
        ids = list(dict.fromkeys(session.get("planner", [])))
        name = request.form.get("name", "").strip()
        note = request.form.get("note", "").strip()
        status = request.form.get("status", "planned")
        start_date = request.form.get("start_date", "").strip()
        # Số ngày người dùng chọn được lưu riêng với số ngày gợi ý để dự trù chi phí.
        duration_days = request.form.get("duration_days", type=int)
        if len(ids) < 2 or len(ids) > 10:
            flash("Chọn từ 2 đến 10 điểm đến để lưu chuyến đi.", "error")
            return redirect(url_for("trips"))
        if not (3 <= len(name) <= 80) or len(note) > 500 or status not in {"planned", "completed"}:
            flash("Tên chuyến đi cần 3–80 ký tự; ghi chú tối đa 500 ký tự.", "error")
            return redirect(url_for("trips"))
        # Khi biểu mẫu gửi ô số ngày, giá trị phải là số nguyên dương SQLite lưu được.
        if "duration_days" in request.form and (duration_days is None or not 1 <= duration_days <= 2**63 - 1):
            flash("Vui lòng nhập số ngày đi hợp lệ (số nguyên dương).", "error")
            return redirect(url_for("trips"))
        try:
            # Có thể bỏ trống ngày. Chuyến đã hoàn thành chỉ nhận ngày hôm nay hoặc trước đó.
            parsed_date = date.fromisoformat(start_date) if start_date else None
            if status == "completed" and parsed_date and parsed_date > date.today():
                raise ValueError("Chuyến hoàn thành không thể có ngày khởi hành trong tương lai.")
        except ValueError:
            flash("Ngày khởi hành không hợp lệ hoặc nằm trong tương lai với chuyến đã hoàn thành.", "error")
            return redirect(url_for("trips"))
        db = get_db()
        valid_ids = {r[0] for r in db.execute("SELECT id FROM destinations")}
        if not set(ids) <= valid_ids:
            abort(400)
        # Lưu thông tin chuyến và thứ tự các điểm trong cùng giao dịch SQLite.
        with db:
            trip_id = db.execute(
                "INSERT INTO trips(user_id,name,status,start_date,note,duration_days) VALUES (?,?,?,?,?,?)",
                (g.user["id"], name, status, start_date or None, note, duration_days)).lastrowid
            db.executemany("INSERT INTO trip_items(trip_id,destination_id,position) VALUES (?,?,?)",
                           [(trip_id, i, index) for index, i in enumerate(ids)])
        # Sau khi lưu thành công mới xóa danh sách điểm đang nằm trong bản nháp.
        session["planner"] = []
        flash("Đã lưu chuyến đi!" + (" Gợi ý đã được cập nhật." if status == "completed" else ""), "success")
        return redirect(url_for("trips") + "#saved-trips")

    def owned_trip(trip_id):
        # Kiểm tra ID chuyến và ID tài khoản để chỉ thao tác trên chuyến của mình.
        trip = get_db().execute("SELECT * FROM trips WHERE id=? AND user_id=?",
                                (trip_id, g.user["id"])).fetchone()
        if not trip:
            abort(404)
        return trip

    @app.post("/trips/<int:trip_id>/complete")
    @login_required
    def complete_trip(trip_id):
        trip = owned_trip(trip_id)
        if trip["start_date"] and date.fromisoformat(trip["start_date"]) > date.today():
            flash("Chuyến đi có ngày khởi hành trong tương lai; chưa thể đánh dấu hoàn thành.", "error")
            return redirect(url_for("trips"))
        # Chuyến bắt đầu được tính vào dữ liệu gợi ý từ lần đọc mô hình tiếp theo.
        with get_db():
            get_db().execute("UPDATE trips SET status='completed' WHERE id=? AND user_id=?",
                             (trip_id, g.user["id"]))
        flash("Đã hoàn thành chuyến đi. Dữ liệu gợi ý đã cập nhật.", "success")
        return redirect(url_for("trips") + "#saved-trips")

    @app.post("/trips/<int:trip_id>/delete")
    @login_required
    def delete_trip(trip_id):
        owned_trip(trip_id)
        # Khóa ngoại trong SQLite tự xóa các dòng điểm đến gắn với chuyến này.
        with get_db():
            get_db().execute("DELETE FROM trips WHERE id=? AND user_id=?", (trip_id, g.user["id"]))
        flash("Đã xóa chuyến đi và cập nhật dữ liệu gợi ý.", "success")
        return redirect(url_for("trips") + "#saved-trips")

    # GET hiển thị biểu mẫu tài khoản. POST xử lý thông tin gửi từ biểu mẫu.
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(url_for("home"))
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()[:254]
            password = request.form.get("password", "")
            user = get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            # Kiểm tra mật khẩu nhập vào dựa trên bản băm đã lưu.
            if len(password) <= 256 and user and check_password_hash(user["password_hash"], password):
                planner = session.get("planner", [])
                next_url = safe_next()
                # Khởi tạo lại phiên đăng nhập và chép danh sách điểm trong bản nháp sang phiên mới.
                session.clear()
                session.update(user_id=user["id"], planner=planner)
                session.permanent = True
                flash(f"Chào {user['name']}, cùng tìm chuyến đi mới nhé!", "success")
                return redirect(next_url)
            flash("Email hoặc mật khẩu chưa đúng.", "error")
        return render_template("auth.html", mode="login", active="login")

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(url_for("home"))
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirmation = request.form.get("confirm_password", "")
            error = None
            if not 2 <= len(name) <= 60:
                error = "Tên hiển thị cần từ 2 đến 60 ký tự."
            elif len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                error = "Vui lòng nhập email hợp lệ."
            elif not 8 <= len(password) <= 256:
                error = "Mật khẩu cần từ 8 đến 256 ký tự."
            elif password != confirmation:
                error = "Hai mật khẩu chưa trùng nhau."
            if error:
                flash(error, "error")
            else:
                db = get_db()
                try:
                    with db:
                        # Lưu bản băm của mật khẩu và lấy ID của tài khoản vừa tạo.
                        user_id = db.execute("INSERT INTO users(name,email,password_hash) VALUES (?,?,?)",
                                             (name, email, generate_password_hash(password))).lastrowid
                    planner = session.get("planner", [])
                    session.clear()
                    session.update(user_id=user_id, planner=planner)
                    session.permanent = True
                    flash("Tạo tài khoản thành công. Chuyến đi mới đang chờ bạn!", "success")
                    return redirect(url_for("home"))
                except sqlite3.IntegrityError:
                    flash("Email này đã được đăng ký.", "error")
        return render_template("auth.html", mode="register", active="login")

    @app.post("/logout")
    def logout():
        session.clear()
        flash("Bạn đã đăng xuất.", "success")
        return redirect(url_for("home"))

    # Trang giải thích thuật toán và các đường dẫn trả JSON hoặc dữ liệu mẫu.
    @app.route("/how-it-works")
    def how_it_works():
        catalog, by_id, model = catalog_and_model()
        demo_count = get_db().execute("SELECT COUNT(*) FROM trips WHERE is_demo=1 AND status='completed'").fetchone()[0]
        related = enrich(model.recommend({1: 1}, limit=5), by_id)
        matrix_ids = [1, 2, 3, 4, 5]
        return render_template("how.html", active="how", model=model, demo_count=demo_count,
                               real_count=model.trip_count-demo_count, catalog_count=len(catalog),
                               related=related, matrix_items=[by_id[i] for i in matrix_ids])

    @app.get("/api/recommendations/<int:destination_id>")
    def api_recommendations(destination_id):
        # API dùng cùng mô hình gợi ý, trả điểm và số chuyến chung dưới dạng JSON.
        catalog, by_id, model = catalog_and_model()
        if destination_id not in by_id:
            return jsonify(error="Không tìm thấy điểm đến."), 404
        result = enrich(model.recommend({destination_id: 1}, limit=6), by_id)
        return jsonify(source=by_id[destination_id]["name"], method="item_based_cosine",
                       sample_data=True, training_trip_count=model.trip_count,
                       min_common_trips=model.min_common, min_similarity=model.min_similarity,
                       items=[dict(id=d["id"], name=d["name"], slug=d["slug"],
                                   score=round(d["recommendation"]["score"], 6),
                                   common_trips=d["recommendation"]["overlap"],
                                   fallback=d["recommendation"]["fallback"]) for d in result])

    @app.route("/data/demo-trips.csv")
    def download_demo_data():
        # Chỉ xuất dữ liệu mô phỏng, không xuất chuyến riêng của người dùng.
        return Response((Path(app.root_path) / "data/trips.csv").read_text(encoding="utf-8"),
                        content_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": "attachment; filename=vivu_demo_trips.csv"})

    @app.route("/health")
    def health():
        # Một truy vấn đơn giản xác nhận ứng dụng đọc được cơ sở dữ liệu.
        get_db().execute("SELECT 1").fetchone()
        return jsonify(status="ok")

    @app.route("/credits")
    def credits():
        items = json.loads((Path(app.root_path) / "data/image_credits.json").read_text(encoding="utf-8"))
        return render_template("credits.html", items=items, active="")

    # Khi Flask gặp các mã lỗi này, ứng dụng dựng trang thông báo bằng error.html.
    @app.errorhandler(404)
    def not_found(error):
        return render_template("error.html", code=404,
                               message="Điểm đến này chưa có trong hành trình.", active=""), 404

    @app.errorhandler(400)
    def bad_request(error):
        return render_template("error.html", code=400, message=error.description, active=""), 400

    @app.errorhandler(413)
    def too_large(error):
        return render_template("error.html", code=413,
                               message="Dữ liệu gửi lên quá lớn. Vui lòng thử lại.", active=""), 413

    return app


if __name__ == "__main__":
    # Debug mặc định tắt. Mở http://127.0.0.1:5000 sau khi chạy.
    create_app().run(host=os.environ.get("HOST", "127.0.0.1"),
                     port=int(os.environ.get("PORT", "5000")), debug=False)
