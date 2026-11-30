from django.contrib import admin

from .models import ChiTietKetQua, KetQuaThue, KyThue, NopThue


class ChiTietInline(admin.TabularInline):
    model = ChiTietKetQua
    extra = 0
    can_delete = False


@admin.register(KyThue)
class KyThueAdmin(admin.ModelAdmin):
    list_display = ("ho", "nam", "quy", "trang_thai", "han_nop", "ngay_chot")
    list_filter = ("trang_thai", "nam", "quy")


@admin.register(KetQuaThue)
class KetQuaThueAdmin(admin.ModelAdmin):
    list_display = ("ky", "phien_ban", "trang_thai", "tong_doanh_thu", "thue_gtgt", "thue_tncn", "ngay_tao")
    list_filter = ("trang_thai",)
    inlines = [ChiTietInline]


@admin.register(NopThue)
class NopThueAdmin(admin.ModelAdmin):
    list_display = ("ky", "sac_thue", "dia_diem", "so_tien", "ngay_nop", "so_chung_tu", "da_huy")
    list_filter = ("sac_thue", "da_huy")
