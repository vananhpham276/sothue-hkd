from django.contrib import admin

from accounts.admin_utils import ChiXemAdmin, ChiXemInline

from .models import ChiTietKetQua, KetQuaThue, KyThue, NopThue


class ChiTietInline(ChiXemInline):
    model = ChiTietKetQua


@admin.register(KyThue)
class KyThueAdmin(ChiXemAdmin):
    list_display = ("ho", "nam", "quy", "trang_thai", "han_nop", "ngay_chot")
    list_filter = ("trang_thai", "nam", "quy")


@admin.register(KetQuaThue)
class KetQuaThueAdmin(ChiXemAdmin):
    list_display = ("ky", "phien_ban", "trang_thai", "tong_doanh_thu", "thue_gtgt", "thue_tncn", "ngay_tao")
    list_filter = ("trang_thai",)
    inlines = [ChiTietInline]


@admin.register(NopThue)
class NopThueAdmin(ChiXemAdmin):
    list_display = ("ky", "sac_thue", "dia_diem", "so_tien", "ngay_nop", "so_chung_tu", "da_huy")
    list_filter = ("sac_thue", "da_huy")
