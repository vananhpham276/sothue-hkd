from django.contrib import admin

from .models import NhatKy, ThongBao


@admin.register(NhatKy)
class NhatKyAdmin(admin.ModelAdmin):
    list_display = ("thoi_diem", "nguoi_dung", "ho", "hanh_dong", "doi_tuong", "doi_tuong_id")
    list_filter = ("hanh_dong", "ho")
    date_hierarchy = "thoi_diem"

    # Nhật ký chỉ được đọc (NFR04).
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ThongBao)
class ThongBaoAdmin(admin.ModelAdmin):
    list_display = ("ngay_tao", "ho", "loai", "tieu_de", "han", "da_doc")
    list_filter = ("loai", "da_doc")
