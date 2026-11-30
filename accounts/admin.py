from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import NguoiDung

admin.site.site_header = "Quản trị hệ thống thuế hộ kinh doanh Nhóm 2"
admin.site.site_title = "Quản trị"
admin.site.index_title = "Danh mục quản trị"


@admin.register(NguoiDung)
class NguoiDungAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "vai_tro", "ho_kinh_doanh", "is_active")
    list_filter = ("vai_tro", "is_active")
    fieldsets = UserAdmin.fieldsets + (
        ("Vai trò trong hệ thống", {"fields": ("vai_tro", "ho_kinh_doanh", "so_dien_thoai")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Vai trò trong hệ thống", {"fields": ("vai_tro", "ho_kinh_doanh")}),
    )
