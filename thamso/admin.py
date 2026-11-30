from django.contrib import admin

from .models import NgayNghi, PhienBanThamSo, ThamSo


class PhienBanInline(admin.TabularInline):
    model = PhienBanThamSo
    extra = 0
    fields = ("gia_tri", "hieu_luc_tu", "hieu_luc_den", "can_cu", "nguoi_tao", "ngay_tao")
    readonly_fields = ("nguoi_tao", "ngay_tao")


@admin.register(ThamSo)
class ThamSoAdmin(admin.ModelAdmin):
    list_display = ("ma", "ten", "kieu", "la_tham_so_phap_ly")
    list_filter = ("kieu", "la_tham_so_phap_ly")
    search_fields = ("ma", "ten")
    inlines = [PhienBanInline]

    def save_formset(self, request, form, formset, change):
        for pb in formset.save(commit=False):
            if not pb.pk:
                pb.nguoi_tao = request.user
            pb.save()
        for pb in formset.deleted_objects:
            pb.delete()


@admin.register(PhienBanThamSo)
class PhienBanThamSoAdmin(admin.ModelAdmin):
    list_display = ("tham_so", "gia_tri", "hieu_luc_tu", "hieu_luc_den", "nguoi_tao")
    list_filter = ("tham_so",)
    readonly_fields = ("nguoi_tao", "ngay_tao")

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.nguoi_tao = request.user
        super().save_model(request, obj, form, change)


@admin.register(NgayNghi)
class NgayNghiAdmin(admin.ModelAdmin):
    list_display = ("ngay", "ten")
    date_hierarchy = "ngay"
