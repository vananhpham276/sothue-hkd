from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from accounts import views as acc
from doanhthu import views as dt
from hokd import views as hk
from nhatky import views as nk
from thamso import views as ts
from thue import views as th

urlpatterns = [
    path("quan-tri/", admin.site.urls),
    path("dang-nhap/", auth_views.LoginView.as_view(), name="dang-nhap"),
    path("dang-xuat/", auth_views.LogoutView.as_view(), name="dang-xuat"),
    path("doi-mat-khau/", auth_views.PasswordChangeView.as_view(template_name="accounts/doi_mat_khau.html", success_url="/"), name="doi-mat-khau"),
    path("", acc.TrangChuView.as_view(), name="trang-chu"),
    # Quản trị viên
    path("chu-ho/", acc.ChuHoListView.as_view(), name="chu-ho"),
    path("chu-ho/<int:pk>/khoa/", acc.ChuHoKhoaView.as_view(), name="chu-ho-khoa"),
    path("tham-so/", ts.DanhSachView.as_view(), name="tham-so"),
    path("tham-so/<int:pk>/", ts.ChiTietView.as_view(), name="tham-so-chi-tiet"),
    path("tham-so/phien-ban/<int:pk>/thu-hoi/", ts.ThuHoiView.as_view(), name="tham-so-thu-hoi"),
    # Hộ kinh doanh
    path("ho-so/", hk.HoSoView.as_view(), name="ho-so"),
    path("ho-so/sua/", hk.HoSuaView.as_view(), name="ho-sua"),
    path("ho-so/<str:loai>/them/", hk.ThanhPhanView.as_view(), name="thanh-phan-them"),
    path("ho-so/<str:loai>/<int:pk>/", hk.ThanhPhanView.as_view(), name="thanh-phan-sua"),
    path("phuong-phap/", hk.PhuongPhapView.as_view(), name="phuong-phap"),
    path("phuong-phap/<int:nam>/", hk.PhuongPhapView.as_view(), name="phuong-phap"),
    path("nguoi-ghi-so/", acc.GhiSoListView.as_view(), name="ghi-so"),
    path("nguoi-ghi-so/<int:pk>/", acc.GhiSoSuaView.as_view(), name="ghi-so-sua"),
    path("nguoi-ghi-so/<int:pk>/khoa/", acc.GhiSoKhoaView.as_view(), name="ghi-so-khoa"),
    # Doanh thu
    path("doanh-thu/", dt.DanhSachView.as_view(), name="giao-dich"),
    path("doanh-thu/ghi/", dt.GhiView.as_view(), name="ghi-doanh-thu"),
    path("doanh-thu/<int:pk>/", dt.GhiView.as_view(), name="sua-doanh-thu"),
    path("doanh-thu/<int:pk>/huy/", dt.HuyView.as_view(), name="huy-doanh-thu"),
    # Thuế
    path("thue/", th.DanhSachKyView.as_view(), name="ky-thue"),
    path("thue/<int:nam>/<int:quy>/", th.QuyView.as_view(), name="quy"),
    path("thue/<int:nam>/<int:quy>/tinh/", th.ThaoTacKyView.as_view(), {"viec": "tinh"}, name="tinh-quy"),
    path("thue/<int:nam>/<int:quy>/chot/", th.ThaoTacKyView.as_view(), {"viec": "chot"}, name="chot-quy"),
    path("thue/<int:nam>/<int:quy>/mo-lai/", th.ThaoTacKyView.as_view(), {"viec": "mo-lai"}, name="mo-lai-quy"),
    path("doi-chieu/", th.DoiChieuView.as_view(), name="doi-chieu"),
    path("nop-thue/", th.NopThueView.as_view(), name="nop-thue"),
    path("nop-thue/<int:pk>/huy/", th.HuyNopThueView.as_view(), name="huy-nop-thue"),
    path("so-s2a/", th.SoS2aView.as_view(), name="so-s2a"),
    path("bao-cao/", th.BaoCaoView.as_view(), name="bao-cao"),
    path("nhat-ky/", nk.NhatKyView.as_view(), name="nhat-ky"),
    path("thong-bao/", nk.ThongBaoView.as_view(), name="thong-bao"),
    path("thong-bao/<int:pk>/", nk.ThongBaoView.as_view(), name="thong-bao-doc"),
]
