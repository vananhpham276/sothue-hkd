# Hệ thống quản lý doanh thu và nghĩa vụ thuế cho Hộ kinh doanh Nhóm 2

Project 3 – Ứng dụng web Django hiện thực thiết kế của Project 2.
Sinh viên: Phạm Thị Vân Anh (202490098) · GVHD: ThS. Phạm Thị Phương Giang

## Cài đặt lần đầu (Windows, PowerShell)

1. Cài Python 3.12 trở lên và Git (chỉ làm một lần, mở lại PowerShell sau khi cài):

   ```powershell
   winget install -e --id Python.Python.3.12
   winget install -e --id Git.Git
   ```

2. Trong thư mục dự án, tạo môi trường ảo và cài thư viện:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

   Nếu PowerShell chặn script kích hoạt: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

3. Tạo CSDL, nạp tham số thuế, tạo tài khoản quản trị:

   ```powershell
   python manage.py migrate
   python manage.py khoi_tao_du_lieu
   python manage.py createsuperuser
   ```

4. Tùy chọn, tạo dữ liệu trình diễn (hai hộ giả lập, 448 giao dịch năm 2026):

   ```powershell
   python manage.py tao_du_lieu_demo
   ```

   Lệnh chỉ chạy khi `DEBUG` bật. Tài khoản `demo_quantri`, `demo_taphoa`, `demo_quanan`, `demo_ghiso`; mật khẩu ở hằng `MAT_KHAU` trong `accounts/management/commands/tao_du_lieu_demo.py`. Thêm `--lam-lai` để tạo lại từ đầu.

5. Chạy thử và kiểm thử:

   ```powershell
   python manage.py runserver
   python manage.py test
   ```

   Mở http://127.0.0.1:8000 · Trang quản trị: http://127.0.0.1:8000/quan-tri/

## Nhắc hạn hằng ngày

Đặt lịch chạy mỗi ngày một lần bằng Windows Task Scheduler hoặc cron:

```powershell
python manage.py nhac_han
```

Thêm `--ngay YYYY-MM-DD` để thử với một ngày khác.

Tài liệu: [hướng dẫn sử dụng](docs/HUONG_DAN_SU_DUNG.md), [báo cáo Project 3](docs/BAO_CAO_PROJECT_3.docx).

## Cấu trúc

| App | Nội dung | Yêu cầu / Use case |
|---|---|---|
| `config` | Cấu hình (tiếng Việt, múi giờ VN, phiên 30 phút, SQLite/PostgreSQL) | NFR03, NFR08 |
| `accounts` | Người dùng 3 vai trò, phân quyền, tách dữ liệu theo hộ, trang chủ | FR01–FR03 · UC01, UC03, UC05 |
| `hokd` | Hộ kinh doanh, nhóm ngành (Bảng A.2), ngành nghề, địa điểm, phương pháp TNCN theo năm | FR04–FR05 · UC04, UC12 |
| `thamso` | Tham số thuế có phiên bản và thời gian hiệu lực (Bảng A.5), ngày nghỉ lễ | FR16, NFR02 · UC02 |
| `doanhthu` | Giao dịch doanh thu, hủy mềm, chặn sửa kỳ đã chốt, doanh thu sàn TMĐT | FR06–FR07 · UC08, UC09 |
| `thue` | Kỳ thuế, kết quả tính (kèm bản chụp tham số), chi tiết theo ngành × địa điểm, nộp thuế | FR08–FR12 · UC10, UC13–UC16 |
| `nhatky` | Nhật ký thao tác (chỉ đọc), thông báo cảnh báo và nhắc hạn | FR14, FR17 · UC07, UC17 |

## Quy ước

- Tiền lưu bằng `Decimal`, đơn vị đồng, không có phần lẻ (NFR01).
- Tỷ lệ lưu dạng thập phân: `0.01` = 1%.
- Không ghi cứng ngưỡng hay tỷ lệ trong mã; luôn lấy qua `thamso.services.lay_gia_tri(ma, ngay)`.
- View nghiệp vụ kế thừa `accounts.permissions.HoKinhDoanhMixin` / `ChuHoMixin` và lọc theo `self.ho`.
- Không xóa cứng giao dịch; mọi thay đổi ghi qua `nhatky.services.ghi_nhat_ky` (NFR04).

## Tiến độ

- [x] Tuần 1: khung dự án, models, tham số Bảng A.5, admin, trang chủ
- [x] Tuần 2: module tính thuế `thue/engine.py` + unit test (ví dụ A.4)
- [x] Tuần 3: đăng nhập theo vai trò, hồ sơ hộ, ủy quyền, ghi nhận doanh thu, nhật ký
- [x] Tuần 4: nghĩa vụ quý (Mẫu 01/CNKD), chốt/mở kỳ, nộp thuế, sổ S2a-HKD, nhắc hạn, báo cáo
- [x] Tuần 5: dữ liệu demo, kiểm thử chấp nhận, hướng dẫn sử dụng
