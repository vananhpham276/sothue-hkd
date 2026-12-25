# Tóm tắt buổi làm việc ngày 30/11/2026

Đề tài: Hệ thống quản lý doanh thu và nghĩa vụ thuế cho Hộ kinh doanh Nhóm 2
(Project 2: phân tích, thiết kế · Project 3: chương trình Django)

---

## 1. Các việc đã làm hôm nay

| # | Việc | Kết quả |
|---|---|---|
| 1 | Đọc `Mota.md` và báo cáo Project 2 | Báo cáo đang dừng ở mục đặc tả use case; còn thiếu DFD, các sơ đồ và toàn bộ Chương 3 |
| 2 | Lập kế hoạch Project 3 song song Project 2, xong trước 31/12/2026 | Kế hoạch 5 tuần, xem mục 2 |
| 3 | Dựng khung Project 3 (tuần 1) | Thư mục `F:\HUST\3.0.2. Project 3`: Django 5.2, 6 app, models đầy đủ, tham số Bảng A.5, admin, trang đăng nhập, trang chủ, 12 test |
| 4 | Cài công cụ | Python 3.12.10, Git 2.56.1 (qua winget); môi trường ảo `.venv` |
| 5 | Chạy kiểm tra | `migrate` và nạp dữ liệu thành công; **12/12 test đạt** |
| 6 | Git và GitHub | Cấu hình tên `vananhpham276`; đẩy lên https://github.com/vananhpham276/sothue-hkd (nhánh `main`, commit `8a19d40`) |
| 7 | Rà soát và sửa báo cáo Project 2 | 2 bản sửa đặt cạnh file gốc (xem mục 4) |

---

## 2. Kế hoạch Project 3 (tháng 12/2026)

Nguyên tắc: mỗi phần thiết kế còn thiếu của Project 2 được lấy ra từ mã nguồn Project 3 (models thành ERD và từ điển dữ liệu, module tính thuế thành thuật toán, unit test thành ca kiểm thử).

| Tuần | Project 3 (code) | Project 2 (báo cáo) | Mốc |
|---|---|---|---|
| 1 · 30/11–06/12 | Khung dự án, models, tham số A.5, admin ✅ | Sửa lỗi nhất quán ✅; vẽ sơ đồ lớp, ERD | Admin chạy được ✅ |
| 2 · 07/12–13/12 | Module tính thuế `thue/engine.py` + unit test, hạn nộp R16 | Thuật toán, sơ đồ hoạt động UC13, bảng ca kiểm thử | Test khớp ví dụ A.4 (19,2 + 7,0 triệu) |
| 3 · 14/12–20/12 | Đăng nhập theo vai trò, hồ sơ hộ, ủy quyền, phương pháp năm, ghi nhận doanh thu, nhật ký | Sơ đồ tuần tự UC08, UC13, UC14; wireframe | Demo luồng nhập liệu |
| 4 · 21/12–27/12 | Nghĩa vụ quý (Mẫu 01/CNKD), chốt/mở kỳ, nộp thuế, sổ S2a-HKD, nhắc hạn, biểu đồ, quản trị tham số | Hoàn thiện Chương 3, DFD | Chạy trọn 1 năm dữ liệu giả |
| 5 · 28/12–31/12 | Dữ liệu demo, kiểm thử, hướng dẫn sử dụng | Báo cáo Project 3 | 31/12 gắn tag v1.0 |

Cắt trước nếu trễ: FR11 (đối chiếu năm), FR15 (biểu đồ). Không cắt: module tính thuế, chốt kỳ, sổ S2a-HKD.

---

## 3. Những gì đã có trên GitHub

| App | Nội dung |
|---|---|
| `config` | Cấu hình: tiếng Việt, giờ Việt Nam, phiên hết hạn sau 30 phút, SQLite (tự chuyển PostgreSQL khi có biến môi trường) |
| `accounts` | Người dùng 3 vai trò (Quản trị, Chủ hộ, Người ghi sổ), phân quyền và tách dữ liệu theo hộ, trang chủ |
| `hokd` | Hộ kinh doanh, 5 nhóm ngành (Bảng A.2), ngành nghề, địa điểm, phương pháp TNCN theo năm |
| `thamso` | Tham số thuế có thời gian hiệu lực, chặn trùng thời gian, bắt buộc căn cứ pháp lý; ngày nghỉ lễ; lệnh `khoi_tao_du_lieu` |
| `doanhthu` | Giao dịch doanh thu, hủy mềm, không sửa được kỳ đã chốt, doanh thu sàn TMĐT |
| `thue` | Kỳ thuế, kết quả tính (lưu kèm tham số đã dùng), chi tiết theo ngành × địa điểm, nộp thuế |
| `nhatky` | Nhật ký thao tác (chỉ đọc), thông báo cảnh báo và nhắc hạn |

Chưa có: module tính thuế và các màn hình nghiệp vụ (theo kế hoạch tuần 2–4). Hiện chỉ xem được trang đăng nhập, trang chủ và trang quản trị.

---

## 4. Bản sửa báo cáo Project 2

Hai file trong `F:\HUST\3.0.1. Project 2`:

- `0. BÁO CÁO - bản sửa (theo dõi thay đổi).docx`: 88 thay đổi, 8 ghi chú, người sửa là Claude. Xem ở tab **Review** trong Word.
- `0. BÁO CÁO - bản sửa.docx`: đã chấp nhận hết thay đổi và cập nhật mục lục.

**Đã sửa trực tiếp:**
- Đánh số: 2.5.4 thành 2.4.4; 2.6–2.6.7 thành 2.5–2.5.7; Bảng 2.8, 2.9, 2.10 thành 2.7, 2.8, 2.9.
- Dẫn chiếu sai: "Bảng 2.12" thành "Bảng A.3"; bỏ 6 chỗ dẫn chiếu R28 (Bảng A.3 chỉ có R01–R27; nội dung đã nằm trong R21).
- Bổ sung Bảng 2.10 (các phương pháp TNCN được phép theo năm) và Bảng 2.11 (phân bổ mức trừ 01 tỷ), là hai bảng UC12, UC13 đã dẫn chiếu nhưng chưa có.
- Mâu thuẫn nội dung: mô phỏng so sánh hai phương pháp chuyển thành hướng mở rộng (mục 1.6, A.4); "tiến gần 03 tỷ" thành "vượt 03 tỷ"; "người nhập liệu" thành "người ghi sổ"; "Tuần 3" thành "Chương 3".
- Lỗi chữ: "ổn định 02 năm"; "0,5%)"; thêm tỷ lệ 5% còn thiếu ở Bảng A.5; "cùng thời hạn với thuế GTGT".

**Cần tự kiểm tra (đã ghi chú trong file):**
- Dẫn luật GTGT không thống nhất giữa mục 1.1 (Luật 149/2025/QH15) và A.1 (Luật 09/2026/QH16).
- Dòng TH5 của Bảng 2.10 và cách xử lý thuế sàn ở Bảng 2.11 là cách hiểu R14, R21, cần đối chiếu văn bản.
- NFR01 nên ghi rõ làm tròn ở bước nào.
- Hình vẽ: chưa có Hình 2.1, 2.2; bỏ đầu mũi tên ở đường nối Chủ hộ – UC17 (Hình 2.3, 2.6).
- Còn thiếu: Lời cảm ơn, Danh mục bảng/hình/từ viết tắt, Kết luận, Tài liệu tham khảo; phần còn lại của Chương 2 và toàn bộ Chương 3.
- `Mota.md` ghi "dưới 3 tỷ", báo cáo ghi "đến 3 tỷ" (báo cáo đúng theo R02).

---

## 5. Cách chạy thử code đã đẩy lên GitHub

### Cách A: trên máy này (đã có sẵn code và môi trường)

Mở PowerShell (Start → gõ `Terminal`), rồi chạy từng lệnh:

```powershell
cd "F:\HUST\3.0.2. Project 3"
```

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Lệnh trên chỉ cần chạy một lần, để tạo tài khoản quản trị (tự đặt tên đăng nhập và mật khẩu).

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Mở trình duyệt:
- http://127.0.0.1:8000: trang chủ (đăng nhập bằng tài khoản vừa tạo)
- http://127.0.0.1:8000/quan-tri/: trang quản trị (xem 20 tham số thuế, nhóm ngành, ngày nghỉ)

Dừng server: bấm `Ctrl + C` trong cửa sổ PowerShell.

Chạy bộ test:

```powershell
.\.venv\Scripts\python.exe manage.py test
```

### Cách B: tải code từ GitHub về một thư mục hoặc máy khác

Cần cài Python 3.12 trở lên và Git trước (xem README). Sau đó:

```powershell
git clone https://github.com/vananhpham276/sothue-hkd.git
```

```powershell
cd sothue-hkd
```

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```powershell
.\.venv\Scripts\python.exe manage.py migrate
```

```powershell
.\.venv\Scripts\python.exe manage.py khoi_tao_du_lieu
```

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

Ghi chú: file CSDL `db.sqlite3` không đưa lên GitHub, nên máy mới phải chạy `migrate` và `khoi_tao_du_lieu`. Các file migration đã có sẵn trong repo, không cần chạy `makemigrations`.

### Xem trang chủ dưới vai trò chủ hộ

Trang chủ của chủ hộ hiển thị doanh thu lũy kế so với ngưỡng 01 tỷ và 03 tỷ. Màn hình nhập liệu chưa làm, nên tạm thời tạo dữ liệu trong trang quản trị:

1. Vào **Hộ kinh doanh → Thêm**: nhập tên, mã số thuế (10 hoặc 12 chữ số), họ tên chủ hộ, địa chỉ. Thêm ít nhất một ngành nghề và một địa điểm ở phần bên dưới.
2. Vào **Người dùng → Thêm**: đặt tên đăng nhập, mật khẩu, chọn vai trò **Chủ hộ kinh doanh** và chọn hộ vừa tạo.
3. Vào **Giao dịch doanh thu → Thêm** vài giao dịch năm 2026.
4. Đăng xuất, đăng nhập lại bằng tài khoản chủ hộ để xem trang chủ.

---

## 6. Lưu ý kỹ thuật và sự cố trong buổi

- Mỗi khi đóng/mở PowerShell mới, gọi Python qua `.\.venv\Scripts\python.exe` như trên (hoặc kích hoạt bằng `.\.venv\Scripts\Activate.ps1`).
- Tên người dùng Office từng bị script đổi thành "Claude" khi bị dừng giữa chừng; đã đặt lại thành "Pham Thi Van Anh 202490098" và xóa phần chữ viết tắt (initials). Kiểm tra lại ở Word: **File → Options → General**.
- Xuất PDF bằng Word chạy ẩn bị treo, nên bố cục trang của bản sửa báo cáo chưa được xem; cần tự lướt hai bảng mới ở mục 2.5.

## 7. Việc tiếp theo

1. Thêm ngày nghỉ Tết Nguyên đán 2027 trong trang quản trị (mục **Ngày nghỉ lễ**). Việc này không ảnh hưởng hạn nộp quý 4/2026 (01/02/2027), vì mùng 1 Tết là 06/02/2027.
2. Duyệt bản sửa báo cáo, xử lý 8 ghi chú, vẽ ERD từ models.
3. Tuần 2: viết `thue/engine.py` và bộ test theo ví dụ A.4.
