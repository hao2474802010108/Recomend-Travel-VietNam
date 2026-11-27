# Vi Vu Việt Nam — Hệ gợi ý điểm đến du lịch bằng Flask

Ứng dụng Python + Flask + HTML + CSS + JavaScript + SQLite. Toàn bộ giao diện tiếng Việt;
các hình ảnh và font đã kèm trong mã nguồn, không cần API key. Tác giả phần mã nguồn mẫu:
được xây dựng phục vụ đồ án học tập của Nguyễn Hữu Hạo.

## 1. Chạy nhanh

Yêu cầu: Python 3.10 trở lên và Internet ở lần đầu cài Flask.

1. Giải nén `ViVuFlask.zip`.
2. Trong VS Code, mở thư mục chứa cả `app.py` và `requirements.txt`.
3. Mở Terminal ngay trong thư mục đó. Lần đầu, cài thư viện của bài tập rồi chạy ứng dụng.

```bash
python -m pip install -r requirements.txt
python app.py
```

Những lần sau chỉ cần chạy `python app.py`. Mở địa chỉ Flask in sau dòng `Running on`, thường là **http://127.0.0.1:5000**. Giữ Terminal mở khi dùng web và nhấn `Ctrl+C` để dừng.
Lần chạy đầu chương trình tự tạo cơ sở dữ liệu và nhập dữ liệu mẫu.

Nếu bạn muốn dùng môi trường Python riêng cho dự án, tạo môi trường bằng lệnh sau.

```bash
python -m venv .venv
```

Trên Windows PowerShell, gọi Python trong `.venv` để chạy `app.py` trực tiếp.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\app.py
```

Trên macOS / Linux:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

Trên macOS/Linux cũng có thể chạy `bash run.sh`.
Nếu máy nhận `py` thay vì `python`, thay `python` bằng `py` trong bước tạo môi trường.

## 2. Tài khoản trải nghiệm

| Nội dung | Giá trị |
| --- | --- |
| Email | demo@vivu.vn |
| Mật khẩu | ViVu@123 |

Hoặc tự đăng ký. Mỗi tài khoản có danh sách yêu thích và chuyến đi riêng.
Tài khoản demo có sẵn Hội An và Đà Lạt trong mục yêu thích.
Đây là tài khoản dùng chung để thử ứng dụng, không lưu thông tin riêng tư vào tài khoản này.

## 3. Chức năng đã làm

- Khám phá 30 điểm đến Việt Nam; phân trang và sắp xếp theo tên, chi phí, lượt chọn.
- Tìm kiếm có dấu hoặc không dấu, kết hợp vùng miền, loại trải nghiệm và ngân sách.
- Chi tiết điểm đến: mô tả, trải nghiệm, ảnh, số ngày, chi phí minh họa, liên kết bản đồ.
- Gợi ý các điểm thường xuất hiện cùng chuyến với điểm đang xem.
- Chọn trực tiếp một điểm đầu vào; bộ lọc vùng miền cho kết quả gợi ý.
- Gợi ý cá nhân từ điểm yêu thích, các điểm đã đi và bản nháp hiện tại.
- Đăng ký, đăng nhập, đăng xuất; mật khẩu lưu dưới dạng hash, không lưu văn bản gốc.
- Thêm/bỏ yêu thích; dữ liệu lưu lâu dài trong SQLite.
- Lên bản nháp chuyến đi không cần tài khoản; giữ bản nháp khi đăng nhập trên cùng trình duyệt.
- Lưu chuyến gồm 2–10 điểm; ghi ngày khởi hành, tên, ghi chú và trạng thái.
- Xem, đánh dấu hoàn thành, xóa chuyến đã lưu; kiểm tra quyền sở hữu.
- Dự trù chi phí bằng số ngày gợi ý × khoảng chi phí mỗi nơi.
- Học bổ sung từ chuyến đã hoàn thành và cập nhật lại khi xóa chuyến.
- Trang “Cách gợi ý”: công thức, số liệu thực trong database, ma trận Cosine và tải CSV mẫu.
- API JSON `/api/recommendations/1` để kiểm tra gợi ý từ Hội An.
- Giao diện responsive, menu điện thoại, nhãn biểu mẫu, hỗ trợ bàn phím.

Ứng dụng chưa tích hợp đặt vé/phòng, thanh toán, dữ liệu giá trực tiếp hoặc tối ưu đường đi.
Danh sách chuyến đi giữ thứ tự bạn chọn, không phải tuyến được tính bằng bản đồ.
Chi phí là số minh họa cho ăn uống/lưu trú, chưa gồm di chuyển liên tỉnh và vé tham quan.

## 4. Tên phương pháp và cách hoạt động

**Item-based Collaborative Filtering sử dụng Cosine Similarity trên ma trận nhị phân
Chuyến đi × Điểm đến** (lọc cộng tác theo địa điểm dựa trên đồng lựa chọn).

Ví dụ dữ liệu:

```csv
trip_id,destination_id
DEMO0001,1
DEMO0001,2
DEMO0001,3
DEMO0002,1
DEMO0002,3
```

Ba dòng `DEMO0001` nghĩa là một chuyến có 3 điểm: Hội An, Đà Nẵng, Huế. Không phải 3 chuyến.
Mỗi điểm đến là một item; mỗi chuyến là một tập lựa chọn.

1. Đếm `N(A)`: số chuyến có địa điểm A.
2. Đếm `N(A,B)`: số chuyến có cả A và B.
3. Tính `sim(A,B) = N(A,B) / sqrt(N(A) * N(B))`.
4. Giữ cặp có ít nhất 2 chuyến chung và Cosine từ 0,10 để hạn chế các cặp ngẫu nhiên.
   Loại điểm đầu vào khỏi kết quả và xếp giảm dần theo Cosine. Với nhiều đầu vào,
   một ứng viên cần đạt ngưỡng với ít nhất một điểm; thứ hạng dùng điểm tổng hợp.
5. Với nhiều điểm quan tâm: lấy trung bình có trọng số của các độ tương đồng.
   Yêu thích: trọng số 2; bản nháp hoặc điểm đã đi: trọng số 1. Một điểm xuất hiện ở nhiều
   nguồn chỉ lấy trọng số lớn nhất, không nhân đôi.

Ví dụ trên bộ dữ liệu ban đầu: chọn Hội An sẽ gợi ý Đà Nẵng rồi Huế. Thứ tự được tính từ
CSV, **không viết cứng cặp Hội An–Đà Nẵng–Huế trong hàm gợi ý**. Các tuyến trong script
sinh dữ liệu là giả thuyết mô phỏng và đã được ghi rõ.

Mỗi thẻ gợi ý nêu số chuyến có chung với điểm đầu vào. Khi có nhiều điểm đầu vào, lý do
trên thẻ dùng điểm có liên quan mạnh nhất; thứ hạng vẫn dựa trên trung bình có trọng số.

- Chưa có lựa chọn: dùng Hội An làm điểm khởi đầu minh họa và cho phép đổi điểm.
- Không có cặp đủ bằng chứng: dùng thứ hạng phổ biến và ghi rõ đây là gợi ý phổ biến.
- Không gợi ý lại điểm đang làm đầu vào; không lấy nhãn vùng miền để giả lập Cosine.
- Chỉ học từ chuyến `completed`, không học từ chuyến `planned`, lượt mở trang hay lượt yêu thích.
- Yêu thích/bản nháp chỉ làm đầu vào cá nhân hóa; chúng không tự tạo số chuyến huấn luyện.

## 5. Data để học nằm ở đâu?

| File / bảng | Nội dung |
| --- | --- |
| `data/destinations.json` | 30 điểm đến, ID, tên, vùng, nhóm, mô tả, chi phí, ảnh |
| `data/trips.csv` | 480 chuyến mô phỏng, 1.401 dòng lựa chọn, seed 42 |
| `data/image_credits.json` | Nguồn ảnh và giấy phép để trang ghi công hiển thị thông tin theo từng ảnh |
| `data/evaluation_demo.json` | Kết quả đánh giá đã lưu để đối chiếu khi chạy `evaluate.py` |
| `tools/generate_demo.py` | Mã sinh lại hai file dữ liệu; các tuyến giả lập có giải thích |
| `instance/vivu.db` → `trips`, `trip_items` | Dữ liệu mô phỏng đã nhập và chuyến tài khoản lưu |
| `recommender.py` | Đếm đồng xuất hiện, tính Cosine và xếp hạng |

**Không phải dữ liệu thật từ Traveloka, Booking hoặc TripAdvisor.** Chi phí cũng là minh họa.
Hình ảnh có thể dùng chung, đã gắn nhãn trong giao diện; nguồn và giấy phép trong `CREDITS.md`.

Thuật toán này không có bước cập nhật trọng số qua nhiều epoch. “Học” là xây tần suất và ma
trận đồng xuất hiện từ dữ liệu. Với bộ nhỏ, chương trình tính lại trực tiếp ở mỗi yêu cầu gợi ý
để thêm/xóa chuyến có hiệu lực ngay; không cần file `.pkl`, GPU, TensorFlow hay scikit-learn.

Muốn thay dữ liệu mẫu: sửa JSON/CSV, giữ các ID khớp nhau. Mỗi trip_id cần ít nhất hai điểm
khác nhau, không lặp điểm trong cùng chuyến. Sau đó dừng ứng dụng, sao lưu database, xóa
`instance/vivu.db`, chạy lại để nhập lại dữ liệu. Thao tác này xóa tài khoản/chuyến lưu trong DB
cũ, nên chỉ làm khi muốn khởi tạo lại. Không cần xóa DB khi thêm chuyến qua giao diện.

## 6. Kịch bản trình bày đồ án trong khoảng 5 phút

1. Mở trang Khám phá, tìm `hoi an` để chứng minh tìm kiếm không dấu.
2. Mở chi tiết Hội An, kéo đến phần gợi ý: Đà Nẵng và Huế nằm đầu.
3. Chỉ ra lý do có chung 93 / 81 chuyến ở bộ dữ liệu ban đầu.
4. Mở “Cách gợi ý” để xem số chuyến, công thức và bảng Cosine.
5. Đăng nhập demo, lưu thêm yêu thích; mở “Gợi ý cho bạn” để xem cá nhân hóa.
6. Thêm ít nhất 2 điểm vào bản nháp, lưu ở trạng thái đang lên kế hoạch.
7. Mở “Cách gợi ý”: số chuyến dùng để học chưa tăng. Đánh dấu hoàn thành rồi xem lại: tăng 1.
8. Xóa chuyến vừa tạo: số chuyến học giảm 1. Thống kê không còn tính chuyến đó.

## 7. Kiểm thử và đánh giá

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python evaluate.py --k 5
```

`tests/test_app.py` kiểm tra công thức bằng số tính tay, dữ liệu không trùng, cold start,
trang công khai/30 trang chi tiết, tìm không dấu, API, CSRF, đăng nhập/đăng ký,
mật khẩu hash, redirect nội bộ, yêu thích, vòng đời chuyến đi và quyền sở hữu dữ liệu.

`evaluate.py` chia 80%/20% **theo trip_id**. Chỉ tính ma trận bằng 80% train. Trong mỗi chuyến
test, giấu một điểm, dùng các điểm còn lại làm đầu vào rồi tính Hit Rate@K và Precision@K.
So sánh với gợi ý phổ biến và chọn ngẫu nhiên. Do chỉ có một đáp án bị giấu, Recall@K bằng
Hit Rate@K. Dữ liệu mô phỏng theo tuyến dễ dự đoán; kết quả cao không chứng minh chất lượng
trên du khách thực. Có thể xem kết quả đã chạy trong `data/evaluation_demo.json`.

## 8. Cấu trúc chính

```text
ViVuFlask/
  app.py                    Các route Flask và kiểm tra biểu mẫu
  db.py                     Kết nối, khởi tạo và nhập SQLite
  recommender.py            Thuật toán gợi ý có chú thích tiếng Việt
  schema.sql                Các bảng dữ liệu
  evaluate.py               Đánh giá bằng tập train/test tách riêng
  wsgi.py                   Entry point WSGI nếu tự triển khai server
  requirements.txt          Chỉ cần cài Flask
  run.sh                    Chạy nhanh macOS/Linux
  templates/                Toàn bộ HTML dùng Jinja2
  static/css/               CSS và khai báo font cục bộ
  static/js/                Menu, biểu mẫu, ẩn/hiện mật khẩu
  static/images/            Ảnh có sẵn để dùng sau khi giải nén
  static/fonts/             Font và giấy phép
  data/                     JSON, CSV, kết quả đánh giá, nguồn ảnh
  tools/generate_demo.py    Mã sinh dữ liệu mô phỏng
  tests/test_app.py         Kiểm thử chức năng
  instance/                 Tự sinh khi chạy, không có sẵn trong ZIP
```

SQLite có thể mở bằng extension SQLite Viewer trong VS Code hoặc DB Browser for SQLite.
Tài khoản ở bảng `users`, yêu thích ở `favorites`, chuyến ở `trips` và các điểm trong chuyến
ở `trip_items`. Không sửa thủ công các khóa ngoại khi ứng dụng đang chạy.

## 9. Một số lỗi thường gặp

- `python` không nhận: cài Python, bật “Add Python to PATH”, mở lại Terminal hoặc thử `py`.
- Nếu gặp `No module named flask`, chạy `python -m pip install -r requirements.txt` rồi dùng cùng lệnh `python` để chạy `app.py`.
- Không thấy CSS: chạy `app.py`, mở địa chỉ localhost; không mở trực tiếp file HTML.
- Cổng 5000 đang bận: PowerShell chạy `$env:PORT="5001"` rồi chạy lại Python;
  macOS/Linux dùng `PORT=5001 .venv/bin/python app.py`.
- Chỉ mở trang mà chưa có dữ liệu: không di chuyển riêng `app.py`; giữ toàn bộ cấu trúc thư mục.
- Chưa thấy dữ liệu mới sau khi sửa CSV: SQLite chỉ nhập dữ liệu mẫu lúc khởi tạo lần đầu,
  đọc kỹ mục 5 trước khi đặt lại DB.
- Khi đổi ảnh/JSON/CSS rồi mở trang cũ, tải lại bằng `Ctrl+F5`.

Ứng dụng chạy local mặc định, debug tắt. Nếu tự đưa lên hosting, cần WSGI server, HTTPS,
đặt `SECRET_KEY` từ biến môi trường, bật `COOKIE_SECURE=1`, bỏ tài khoản demo và bổ sung
giới hạn đăng nhập, sao lưu database theo nhu cầu sử dụng thực. Các mục này không cần để
chạy và trình bày đồ án trên máy cá nhân.
