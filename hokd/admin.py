from django.contrib import admin

from .models import DiaDiem, HoKinhDoanh, NganhNgheHo, NhomNganh, PhuongPhapNam


@admin.register(NhomNganh)
class NhomNganhAdmin(admin.ModelAdmin):
    list_display = ("thu_tu", "ma", "ten")


class NganhNgheInline(admin.TabularInline):
    model = NganhNgheHo
    extra = 0


class DiaDiemInline(admin.TabularInline):
    model = DiaDiem
    extra = 0


class PhuongPhapInline(admin.TabularInline):
    model = PhuongPhapNam
    extra = 0
    readonly_fields = ("nguoi_chon", "ngay_chon")


@admin.register(HoKinhDoanh)
class HoKinhDoanhAdmin(admin.ModelAdmin):
    list_display = ("ten", "ma_so_thue", "ho_ten_chu_ho", "trang_thai")
    search_fields = ("ten", "ma_so_thue", "ho_ten_chu_ho")
    list_filter = ("trang_thai",)
    inlines = [NganhNgheInline, DiaDiemInline, PhuongPhapInline]
