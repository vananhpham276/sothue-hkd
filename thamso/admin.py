from django.contrib import admin

from accounts.admin_utils import ChiXemAdmin, ChiXemInline

from .models import NgayNghi, PhienBanThamSo, ThamSo


class PhienBanInline(ChiXemInline):
    model = PhienBanThamSo
    fields = ("gia_tri", "hieu_luc_tu", "hieu_luc_den", "can_cu", "nguoi_tao", "ngay_tao")
    readonly_fields = ("nguoi_tao", "ngay_tao")


@admin.register(ThamSo)
class ThamSoAdmin(ChiXemAdmin):
    list_display = ("ma", "ten", "kieu", "la_tham_so_phap_ly")
    list_filter = ("kieu", "la_tham_so_phap_ly")
    search_fields = ("ma", "ten")
    inlines = [PhienBanInline]



@admin.register(PhienBanThamSo)
class PhienBanThamSoAdmin(ChiXemAdmin):
    list_display = ("tham_so", "gia_tri", "hieu_luc_tu", "hieu_luc_den", "nguoi_tao")
    list_filter = ("tham_so",)
    readonly_fields = ("nguoi_tao", "ngay_tao")



@admin.register(NgayNghi)
class NgayNghiAdmin(admin.ModelAdmin):
    list_display = ("ngay", "ten")
    date_hierarchy = "ngay"
