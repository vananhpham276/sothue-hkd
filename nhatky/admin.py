from django.contrib import admin

from accounts.admin_utils import ChiXemAdmin

from .models import NhatKy, ThongBao


@admin.register(NhatKy)
class NhatKyAdmin(ChiXemAdmin):
    list_display = ("thoi_diem", "nguoi_dung", "ho", "hanh_dong", "doi_tuong", "doi_tuong_id")
    list_filter = ("hanh_dong", "ho")
    date_hierarchy = "thoi_diem"



@admin.register(ThongBao)
class ThongBaoAdmin(ChiXemAdmin):
    list_display = ("ngay_tao", "ho", "loai", "tieu_de", "han", "da_doc")
    list_filter = ("loai", "da_doc")
