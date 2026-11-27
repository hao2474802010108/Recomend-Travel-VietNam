#!/usr/bin/env bash
# Tiện ích Bash cho macOS và Linux để chuẩn bị Python rồi chạy app.py.
set -euo pipefail
# Chuyển về thư mục chứa script để tìm đúng requirements.txt và app.py.
cd "$(dirname "$0")"
# Tạo môi trường riêng nếu chưa có trình Python của dự án.
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
.venv/bin/python -m pip install -r requirements.txt
printf '\nMở http://127.0.0.1:5000 — Dừng bằng Ctrl+C\n'
# Thay tiến trình Bash bằng Flask để Ctrl+C dừng ứng dụng.
exec .venv/bin/python app.py
