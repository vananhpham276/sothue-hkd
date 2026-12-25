from django.contrib import admin

from accounts.admin_utils import ChiXemAdmin

from .models import GiaoDich


@admin.register(GiaoDich)
class GiaoDichAdmin(ChiXemAdmin):
    list_display = ("ngay_phat_sinh", "ho", "dia_diem", "nganh", "kenh_ban", "so_tien", "so_hoa_don", "da_huy")
    list_filter = ("ho", "kenh_ban", "da_huy")
    date_hierarchy = "ngay_phat_sinh"
    search_fields = ("so_hoa_don", "dien_giai")
    readonly_fields = ("nguoi_tao", "ngay_tao", "nguoi_sua", "ngay_sua")
