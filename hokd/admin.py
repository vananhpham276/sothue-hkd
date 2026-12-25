from django.contrib import admin

from accounts.admin_utils import ChiXemAdmin, ChiXemInline

from .models import DiaDiem, HoKinhDoanh, NganhNgheHo, NhomNganh, PhuongPhapNam


@admin.register(NhomNganh)
class NhomNganhAdmin(ChiXemAdmin):
    list_display = ("thu_tu", "ma", "ten")


class NganhNgheInline(ChiXemInline):
    model = NganhNgheHo


class DiaDiemInline(ChiXemInline):
    model = DiaDiem


class PhuongPhapInline(ChiXemInline):
    model = PhuongPhapNam
    readonly_fields = ("nguoi_chon", "ngay_chon")


@admin.register(HoKinhDoanh)
class HoKinhDoanhAdmin(ChiXemAdmin):
    list_display = ("ten", "ma_so_thue", "ho_ten_chu_ho", "trang_thai")
    search_fields = ("ten", "ma_so_thue", "ho_ten_chu_ho")
    list_filter = ("trang_thai",)
    inlines = [NganhNgheInline, DiaDiemInline, PhuongPhapInline]
