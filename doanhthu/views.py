from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.views import View

from accounts.permissions import HoKinhDoanhMixin
from nhatky.models import NhatKy
from nhatky.services import anh_chup, ghi_nhat_ky

from .forms import GiaoDichForm
from .models import GiaoDich
from .services import canh_bao_vuot_nguong


class DanhSachView(HoKinhDoanhMixin, View):
    def get(self, request):
        qs = self.loc_dia_diem(self.ho.giao_dich.select_related("nganh", "dia_diem"))
        g = request.GET
        tu, den = _ngay(g.get("tu")), _ngay(g.get("den"))
        if tu:
            qs = qs.filter(ngay_phat_sinh__gte=tu)
        if den:
            qs = qs.filter(ngay_phat_sinh__lte=den)
        for ten in ("nganh", "dia_diem"):
            if g.get(ten, "").isdigit():
                qs = qs.filter(**{f"{ten}_id": g[ten]})
        if g.get("kenh") in GiaoDich.KenhBan.values:
            qs = qs.filter(kenh_ban=g["kenh"])
        if g.get("q"):
            qs = qs.filter(Q(so_hoa_don__icontains=g["q"]) | Q(dien_giai__icontains=g["q"]))
        if not g.get("ca_huy"):
            qs = qs.filter(da_huy=False)
        tham_so = g.copy()
        tham_so.pop("trang", None)
        return render(request, "doanhthu/danh_sach.html", {
            "trang": Paginator(qs, 25).get_page(g.get("trang")),
            "tong": qs.filter(da_huy=False).aggregate(t=Sum("so_tien"))["t"] or 0,
            "ds_nganh": self.ho.nganh_nghe.all(), "ds_dia_diem": self.loc_dia_diem(self.ho.dia_diem.all(), "id"),
            "ds_kenh": GiaoDich.KenhBan.choices, "loc": g, "query": tham_so.urlencode(),
        })


def _ngay(s):
    try:
        return parse_date(s or "")
    except ValueError:
        return None


class GhiView(HoKinhDoanhMixin, View):
    """UC08: thêm mới hoặc sửa giao dịch của kỳ chưa chốt."""

    def _gd(self, pk):
        return get_object_or_404(self.loc_dia_diem(self.ho.giao_dich.filter(da_huy=False)), pk=pk) if pk else GiaoDich(ho=self.ho)

    def _trang(self, request, form, pk):
        return render(request, "doanhthu/form.html", {"form": form, "pk": pk})

    def _chan(self, request, gd):
        if gd.pk and gd.ky_da_chot():
            messages.error(request, f"Giao dịch thuộc quý {gd.quy}/{gd.nam} đã chốt. Chủ hộ cần mở lại kỳ trước khi sửa.")
            return redirect("giao-dich")

    def get(self, request, pk=None):
        if not pk and not (self.ho.nganh_nghe.filter(dang_hoat_dong=True).exists() and self.ho.dia_diem.exclude(trang_thai="CHAM_DUT").exists()):
            messages.warning(request, "Hồ sơ hộ cần ít nhất một ngành nghề và một địa điểm trước khi ghi doanh thu.")
            return redirect("ho-so" if request.user.la_chu_ho else "trang-chu")
        gd = self._gd(pk)
        return self._chan(request, gd) or self._trang(request, GiaoDichForm(instance=gd, gioi_han=self.gioi_han), pk)

    @transaction.atomic
    def post(self, request, pk=None):
        gd = self._gd(pk)
        chan = self._chan(request, gd)  # kiểm tra theo ngày cũ; ngày mới do GiaoDich.clean kiểm tra
        if chan:
            return chan
        cu, nam_cu = (anh_chup(gd), gd.nam) if pk else (None, None)
        form = GiaoDichForm(request.POST, instance=gd, gioi_han=self.gioi_han)
        if not form.is_valid():
            return self._trang(request, form, pk)
        gd = form.save(commit=False)
        if pk:
            gd.nguoi_sua = request.user
        else:
            gd.nguoi_tao = request.user
        gd.save()
        ghi_nhat_ky(request.user, NhatKy.HanhDong.SUA if pk else NhatKy.HanhDong.THEM, gd, gia_tri_cu=cu, gia_tri_moi=anh_chup(gd))
        for nam in {gd.nam, nam_cu} - {None}:
            for tb in canh_bao_vuot_nguong(self.ho, nam):
                messages.warning(request, tb.noi_dung if request.user.la_chu_ho else "Doanh thu vừa vượt một ngưỡng thuế. Hãy báo chủ hộ xem thông báo.")
        messages.success(request, f"Đã ghi nhận {gd.so_tien:,.0f} đ.".replace(",", "."))
        return redirect("ghi-doanh-thu" if "tiep" in request.POST else "giao-dich")


class HuyView(HoKinhDoanhMixin, View):
    """UC08-1b: hủy mềm, bắt buộc có lý do."""

    @transaction.atomic
    def post(self, request, pk):
        gd = get_object_or_404(self.loc_dia_diem(self.ho.giao_dich.filter(da_huy=False)), pk=pk)
        ly_do = request.POST.get("ly_do", "").strip()[:500]
        if gd.ky_da_chot():
            messages.error(request, f"Quý {gd.quy}/{gd.nam} đã chốt, không hủy được giao dịch.")
        elif not ly_do:
            messages.error(request, "Phải nhập lý do hủy.")
        else:
            cu = anh_chup(gd)
            gd.da_huy, gd.ly_do_huy, gd.nguoi_sua = True, ly_do, request.user
            gd.save()
            ghi_nhat_ky(request.user, NhatKy.HanhDong.HUY, gd, gia_tri_cu=cu, gia_tri_moi=anh_chup(gd), ghi_chu=ly_do)
            messages.success(request, "Đã hủy giao dịch.")
        return redirect("giao-dich")
