# File này cung cấp đối tượng Flask cho máy chủ WSGI khi triển khai trang web.
from app import create_app

# Máy chủ nhập wsgi:app để chuyển từng yêu cầu HTTP cho ứng dụng Vi Vu xử lý.
app = create_app()
