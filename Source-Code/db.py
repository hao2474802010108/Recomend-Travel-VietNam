"""SQLite: tự tạo dữ liệu lần chạy đầu, không cần cài MySQL."""
import csv  # Đọc lượt chọn điểm đến của các chuyến mẫu.
import json  # Đọc danh mục và chuyển đổi danh sách trải nghiệm.
import sqlite3  # Mở và truy vấn tệp cơ sở dữ liệu địa phương.
from collections import defaultdict
from pathlib import Path

from flask import current_app, g  # Lấy cấu hình và giữ kết nối trong ngữ cảnh Flask.
from werkzeug.security import generate_password_hash  # Băm mật khẩu tài khoản mẫu.


def get_db():
    # Một kết nối cho mỗi request; luôn bật ràng buộc khóa ngoại.
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=20)
        # sqlite3.Row cho phép đọc cột theo tên, ví dụ row["name"].
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    # Flask gọi hàm này khi kết thúc ngữ cảnh ứng dụng để giải phóng kết nối.
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db():
    db = get_db()
    root = Path(current_app.root_path)
    # Tạo bảng và chỉ mục còn thiếu từ tệp lược đồ.
    db.executescript((root / "schema.sql").read_text(encoding="utf-8"))
    with db:
        # Giữ khóa ghi từ lúc kiểm tra đến khi nâng cấp cấu trúc bảng cũ.
        db.execute("BEGIN IMMEDIATE")
        trip_columns = {row["name"] for row in db.execute("PRAGMA table_info(trips)")}
        if "duration_days" not in trip_columns:
            # Dữ liệu cũ giữ nguyên. Số ngày của các chuyến cũ bắt đầu ở giá trị NULL.
            db.execute("""ALTER TABLE trips ADD COLUMN duration_days INTEGER
                CHECK (duration_days IS NULL OR (typeof(duration_days) = 'integer' AND duration_days > 0))""")
    # Chỉ nhập dữ liệu khi database chưa có điểm đến; không ghi đè dữ liệu người dùng.
    if db.execute("SELECT COUNT(*) FROM destinations").fetchone()[0] == 0:
        records = json.loads((root / "data/destinations.json").read_text(encoding="utf-8"))
        # Nhập danh mục và các chuyến mẫu trong cùng một giao dịch.
        with db:
            for item in records:
                # Đổi danh sách trải nghiệm sang chuỗi JSON để lưu trong cột TEXT.
                values = {**item, "highlights": json.dumps(item["highlights"], ensure_ascii=False)}
                db.execute(
                    """INSERT INTO destinations
                    (id,slug,name,subtitle,region,category,description,highlights,cost_min,cost_max,days,image)
                    VALUES (:id,:slug,:name,:subtitle,:region,:category,:description,:highlights,
                    :cost_min,:cost_max,:days,:image)""", values
                )
            # Mỗi dòng CSV là một điểm đến. Gom các dòng cùng mã thành một chuyến.
            groups = defaultdict(list)
            with (root / "data/trips.csv").open(encoding="utf-8", newline="") as file:
                for row in csv.DictReader(file):
                    groups[row["trip_id"]].append(int(row["destination_id"]))
            for sample_id, destination_ids in groups.items():
                trip_id = db.execute(
                    "INSERT INTO trips (name,status,is_demo) VALUES (?, 'completed', 1)",
                    (f"Chuyến mô phỏng {sample_id}",)
                ).lastrowid
                # Dùng mã chuyến vừa tạo và giữ thứ tự điểm đến theo CSV.
                db.executemany(
                    "INSERT INTO trip_items (trip_id,destination_id,position) VALUES (?,?,?)",
                    [(trip_id, dest_id, index) for index, dest_id in enumerate(destination_ids)]
                )
    # Tài khoản mẫu chỉ được tạo một lần khi cấu hình cho phép.
    if current_app.config.get("DEMO_USER_ENABLED", True):
        if not db.execute("SELECT id FROM users WHERE email=?", ("demo@vivu.vn",)).fetchone():
            with db:
                user_id = db.execute(
                    "INSERT INTO users (name,email,password_hash) VALUES (?,?,?)",
                    ("Bạn Vi Vu", "demo@vivu.vn", generate_password_hash("ViVu@123"))
                ).lastrowid
                # Thêm hai điểm yêu thích để tài khoản mẫu có sẵn dữ liệu trải nghiệm.
                db.executemany(
                    "INSERT INTO favorites (user_id,destination_id) VALUES (?,?)",
                    [(user_id, 1), (user_id, 5)]
                )


def destinations():
    # Đọc danh mục theo mã. Đổi chuỗi JSON thành danh sách để hiển thị từng trải nghiệm.
    output = []
    for row in get_db().execute("SELECT * FROM destinations ORDER BY id"):
        item = dict(row)
        item["highlights"] = json.loads(item["highlights"])
        output.append(item)
    return output
