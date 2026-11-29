# HƯỚNG DẪN CÀI ĐẶT 
## 1. Clone dự án từ GitHub

Mở Terminal (hoặc CMD) và chạy lệnh:

```bash
git clone https://github.com/coderhangb/IE104-Food_Review_Forum.git
```

Di chuyển vào thư mục dự án:

```bash
cd IE104-Food_Review_Forum
```

## 2. Chạy Backend (BE)
### Bước 1: Di chuyển vào thư mục Backend

```bash
cd BackEnd
```

### Bước 2: Cài đặt các thư viện cần thiết

```bash
python -m pip install -r requirements.txt
```

### Bước 3: Chạy migrate database

```bash
python manage.py migrate
```

### Bước 4: Tạo dữ liệu mẫu

```bash
python manage.py tao_du_lieu_mau
```

### Bước 5: Khởi động Backend

```bash
py manage.py runserver
```

Sau khi chạy thành công, Backend mặc định hoạt động tại ``http://127.0.0.1:8000``

## 3. Chạy Frontend (FE)
### Bước 1: Di chuyển vào thư mục Frontend

```bash
cd FrontEnd
```

### Bước 2: Cài đặt các thư viện

```bash
npm install
```

### Bước 3: Khởi động Frontend

```bash
npm run dev
```

Sau khi chạy thành công, truy cập đường dẫn được hiển thị trong Terminal ``http://localhost:5173``

## 4. Tài khoản đăng nhập mẫu

Hệ thống cung cấp các tài khoản mẫu sau để thuận tiện cho việc kiểm thử:

| Tài khoản | Mật khẩu | Vai trò |
|---|---|---|
| admin | admin123 | Quản trị viên |
| ngoctran | MamMam123! | Thành viên |
| minhanh | MamMam123! | Thành viên |
| hainam | MamMam123! | Thành viên |
| maichi | MamMam123! | Thành viên |
