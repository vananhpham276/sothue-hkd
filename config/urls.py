from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from accounts import views as accounts_views

urlpatterns = [
    path("quan-tri/", admin.site.urls),
    path("dang-nhap/", auth_views.LoginView.as_view(), name="dang-nhap"),
    path("dang-xuat/", auth_views.LogoutView.as_view(), name="dang-xuat"),
    path("", accounts_views.TrangChuView.as_view(), name="trang-chu"),
]
