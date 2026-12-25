from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from accounts.permissions import ChuHoMixin

from .models import NhatKy

NHAN = {
    "doanhthu.GiaoDich": "Giao dịch doanh thu", "thue.KyThue": "Kỳ thuế", "thue.NopThue": "Nộp thuế",
    "hokd.HoKinhDoanh": "Hồ sơ hộ", "hokd.NganhNgheHo": "Ngành nghề", "hokd.DiaDiem": "Địa điểm",
    "hokd.PhuongPhapNam": "Phương pháp TNCN", "accounts.NguoiDung": "Tài khoản",
}


def thay_doi(nk):
    """Danh sách (trường, cũ, mới) chỉ gồm các trường khác nhau."""
    cu, moi = nk.gia_tri_cu or {}, nk.gia_tri_moi or {}
    return [(k, cu.get(k), moi.get(k)) for k in {**cu, **moi} if cu.get(k) != moi.get(k) and k != "id"]


class NhatKyView(ChuHoMixin, View):
    """UC07."""

    def get(self, request):
        g = request.GET
        qs = NhatKy.objects.filter(ho=self.ho).select_related("nguoi_dung")
        if g.get("nguoi", "").isdigit():
            qs = qs.filter(nguoi_dung_id=g["nguoi"])
        if g.get("hanh_dong") in NhatKy.HanhDong.values:
            qs = qs.filter(hanh_dong=g["hanh_dong"])
        trang = Paginator(qs, 30).get_page(g.get("trang"))
        for nk in trang:
            nk.nhan, nk.thay_doi = NHAN.get(nk.doi_tuong, nk.doi_tuong), thay_doi(nk)
        tham_so = g.copy()
        tham_so.pop("trang", None)
        return render(request, "nhatky/nhat_ky.html", {
            "trang": trang, "ds_nguoi": self.ho.nguoi_dung.all(), "ds_hanh_dong": NhatKy.HanhDong.choices, "loc": g,
            "query": tham_so.urlencode(),
        })


class ThongBaoView(ChuHoMixin, View):
    def get(self, request):
        return render(request, "nhatky/thong_bao.html", {"ds": self.ho.thong_bao.all()[:100]})

    def post(self, request, pk=None):
        if pk:
            tb = get_object_or_404(self.ho.thong_bao, pk=pk)
            tb.da_doc = True
            tb.save(update_fields=["da_doc"])
        else:
            self.ho.thong_bao.update(da_doc=True)
        return redirect("thong-bao")
