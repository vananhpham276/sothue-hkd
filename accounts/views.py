from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.utils import timezone
from django.views.generic import TemplateView

from thamso.services import lay_gia_tri


class TrangChuView(LoginRequiredMixin, TemplateView):
    """Trang chủ: tổng quan doanh thu lũy kế năm so với ngưỡng 01 tỷ và 03 tỷ."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        ho = user.ho_kinh_doanh
        hom_nay = timezone.localdate()
        ctx["nam"] = hom_nay.year
        if ho is None:
            return ctx

        luy_ke = (
            ho.giao_dich.filter(da_huy=False, ngay_phat_sinh__year=hom_nay.year).aggregate(t=Sum("so_tien"))["t"]
            or 0
        )
        nguong_1 = lay_gia_tri("NGUONG_KHONG_CHIU_THUE", hom_nay, mac_dinh=None)
        nguong_3 = lay_gia_tri("NGUONG_TREN_NHOM_2", hom_nay, mac_dinh=None)
        ctx.update(
            ho=ho,
            luy_ke=luy_ke,
            nguong_1=nguong_1,
            nguong_3=nguong_3,
            phan_tram=min(100, round(luy_ke * 100 / nguong_3)) if nguong_3 else None,
            thong_bao=ho.thong_bao.filter(da_doc=False)[:5],
        )
        return ctx
