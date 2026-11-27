/* JavaScript chỉ hỗ trợ giao diện. Các chức năng lưu/tìm kiếm do Flask xử lý. */
// Khi có JavaScript, CSS ẩn nút sắp xếp vì đổi lựa chọn sẽ tự gửi biểu mẫu.
document.documentElement.classList.add('js-enabled');

// Nút menu trên điện thoại bật lớp is-open để CSS hiện danh sách trang.
const menuButton = document.querySelector('.menu-toggle');
const navigation = document.querySelector('.main-nav');
if (menuButton && navigation) {
  menuButton.addEventListener('click', () => {
    const opened = navigation.classList.toggle('is-open');
    // Báo trạng thái đóng hoặc mở cho trình đọc màn hình.
    menuButton.setAttribute('aria-expanded', String(opened));
    menuButton.setAttribute('aria-label', opened ? 'Đóng menu' : 'Mở menu');
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      navigation.classList.remove('is-open');
      menuButton.setAttribute('aria-expanded', 'false');
      menuButton.setAttribute('aria-label', 'Mở menu');
    }
  });
}

// Nút đóng chỉ gỡ thông báo vừa chọn khỏi trang đang xem.
document.querySelectorAll('.dismiss-flash').forEach(button => {
  button.addEventListener('click', () => button.closest('.flash').remove());
});

// Gửi cách sắp xếp mới về Flask để nhận lại danh sách điểm đến theo thứ tự đó.
document.querySelectorAll('[data-auto-submit]').forEach(select => {
  select.addEventListener('change', () => select.form.requestSubmit());
});

// data-target chứa ID của ô mật khẩu mà nút này được phép hiện hoặc ẩn.
document.querySelectorAll('.password-toggle').forEach(button => {
  button.addEventListener('click', () => {
    const field = document.getElementById(button.dataset.target);
    const show = field.type === 'password';
    field.type = show ? 'text' : 'password';
    button.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  });
});

// Điền tài khoản mẫu và đưa con trỏ tới nút đăng nhập để người dùng tự gửi.
const demoButton = document.getElementById('fill-demo');
if (demoButton) {
  demoButton.addEventListener('click', () => {
    document.getElementById('auth-email').value = 'demo@vivu.vn';
    document.getElementById('auth-password').value = 'ViVu@123';
    document.getElementById('auth-email').form.querySelector('button[type=submit]').focus();
  });
}

// Trước khi xóa chuyến, hiện câu hỏi từ data-confirm. Chọn Hủy sẽ chặn lần gửi này.
document.querySelectorAll('form[data-confirm]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
