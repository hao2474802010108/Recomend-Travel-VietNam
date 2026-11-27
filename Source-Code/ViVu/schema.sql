-- Lược đồ SQLite của ứng dụng. Flask đọc tệp này khi khởi động.
-- Bật kiểm tra các khóa ngoại để các liên kết giữa bảng luôn hợp lệ.
PRAGMA foreign_keys = ON;

-- Mỗi dòng là một tài khoản. Email duy nhất và được so sánh không phân biệt hoa thường.
-- password_hash lưu kết quả băm của mật khẩu.
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Danh mục điểm đến. slug là tên dùng trong URL, chi phí tính theo ngày.
-- days là số ngày gợi ý, còn highlights lưu danh sách trải nghiệm dưới dạng JSON.
CREATE TABLE IF NOT EXISTS destinations (
    id INTEGER PRIMARY KEY,
    slug TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    subtitle TEXT NOT NULL,
    region TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    highlights TEXT NOT NULL,
    cost_min INTEGER NOT NULL,
    cost_max INTEGER NOT NULL,
    days INTEGER NOT NULL,
    image TEXT NOT NULL
);

-- Liên kết tài khoản với điểm yêu thích. Khóa chính kép chặn lưu trùng một cặp.
-- Khi xóa tài khoản hoặc điểm đến, các liên kết tương ứng cũng được xóa.
CREATE TABLE IF NOT EXISTS favorites (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    destination_id INTEGER NOT NULL REFERENCES destinations(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, destination_id)
);

-- Lưu chuyến và trạng thái. Chuyến mẫu có thể không có chủ tài khoản.
-- duration_days lưu số ngày đã chọn. NULL dành cho chuyến chưa có số ngày.
CREATE TABLE IF NOT EXISTS trips (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('planned', 'completed')),
    start_date TEXT,
    note TEXT NOT NULL DEFAULT '',
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    duration_days INTEGER CHECK (duration_days IS NULL OR (typeof(duration_days) = 'integer' AND duration_days > 0))
);

-- Mỗi dòng ghi một điểm trong chuyến. position lưu thứ tự, xóa chuyến sẽ xóa các dòng này.
-- Khóa chính kép giữ mỗi điểm xuất hiện tối đa một lần trong cùng chuyến.
CREATE TABLE IF NOT EXISTS trip_items (
    trip_id INTEGER NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
    destination_id INTEGER NOT NULL REFERENCES destinations(id),
    position INTEGER NOT NULL,
    PRIMARY KEY (trip_id, destination_id)
);

-- Chỉ mục giúp tìm nhanh chuyến của một tài khoản và các dòng chứa một điểm đến.
CREATE INDEX IF NOT EXISTS idx_trips_user ON trips(user_id);
CREATE INDEX IF NOT EXISTS idx_trip_items_dest ON trip_items(destination_id);
