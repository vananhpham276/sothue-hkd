from django.contrib import messages
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from accounts.permissions import ChuHoMixin
from nhatky.models import NhatKy
from nhatky.services import anh_chup, ghi_nhat_ky
from thue.models import KyThue

from .forms import DiaDiemForm, HoForm, NganhForm, PhuongPhapForm
from .models import PhuongPhapNam
from .services import phuong_phap_duoc_phep

HD = NhatKy.HanhDong


class HoSoView(ChuHoMixin, View):
    """UC04: thông tin hộ, ngành nghề, địa điểm."""

    can_ho = False

    def get(self, request):
        if self.ho is None:
            return render(request, "form.html", {"form": HoForm(), "tieu_de": "Thiết lập hồ sơ hộ kinh doanh"})
        return render(request, "hokd/ho_so.html", {
            "ho": self.ho, "ds_nganh": self.ho.nganh_nghe.select_related("nhom_nganh"), "ds_dia_diem": self.ho.dia_diem.all(),
        })

    @transaction.atomic
    def post(self, request):
        if self.ho is not None:
            return redirect("ho-so")
        form = HoForm(request.POST)
        if not form.is_valid():
            return render(request, "form.html", {"form": form, "tieu_de": "Thiết lập hồ sơ hộ kinh doanh"})
        ho = form.save()
        request.user.ho_kinh_doanh = ho
        request.user.save(update_fields=["ho_kinh_doanh"])
        ghi_nhat_ky(request.user, HD.THEM, ho, ho=ho, gia_tri_moi=anh_chup(ho))
        messages.success(request, "Đã tạo hồ sơ hộ. Tiếp theo, thêm ngành nghề và địa điểm kinh doanh.")
        return redirect("ho-so")


class HoSuaView(ChuHoMixin, View):
    def _trang(self, request, form):
        return render(request, "form.html", {"form": form, "tieu_de": "Sửa thông tin hộ", "quay_lai": "ho-so"})

    def get(self, request):
        return self._trang(request, HoForm(instance=self.ho))

    def post(self, request):
        cu = anh_chup(self.ho)
        form = HoForm(request.POST, instance=self.ho)
        if not form.is_valid():
            return self._trang(request, form)
        ho = form.save()
        ghi_nhat_ky(request.user, HD.SUA, ho, ho=ho, gia_tri_cu=cu, gia_tri_moi=anh_chup(ho))
        messages.success(request, "Đã cập nhật hồ sơ hộ.")
        return redirect("ho-so")


class ThanhPhanView(ChuHoMixin, View):
    """Thêm, sửa ngành nghề hoặc địa điểm của hộ."""

    LOAI = {"nganh": (NganhForm, "nganh_nghe", "ngành nghề"), "dia-diem": (DiaDiemForm, "dia_diem", "địa điểm")}

    def _form(self, loai, pk, data=None):
        if loai not in self.LOAI:
            raise Http404
        lop, quan_he, ten = self.LOAI[loai]
        ql = getattr(self.ho, quan_he)
        obj = get_object_or_404(ql, pk=pk) if pk else ql.model(ho=self.ho)
        return lop(data, instance=obj), f"{'Sửa' if pk else 'Thêm'} {ten}"

    def get(self, request, loai, pk=None):
        form, tieu_de = self._form(loai, pk)
        return render(request, "form.html", {"form": form, "tieu_de": tieu_de, "quay_lai": "ho-so"})

    def post(self, request, loai, pk=None):
        form, tieu_de = self._form(loai, pk, request.POST)
        cu = anh_chup(form.instance) if pk else None
        if form.is_valid() and loai == "nganh":
            trung = self.ho.nganh_nghe.filter(ten_nganh=form.cleaned_data["ten_nganh"]).exclude(pk=pk)
            if trung.exists():
                form.add_error("ten_nganh", "Hộ đã có ngành nghề này.")
        if not form.is_valid():
            return render(request, "form.html", {"form": form, "tieu_de": tieu_de, "quay_lai": "ho-so"})
        obj = form.save()
        ghi_nhat_ky(request.user, HD.SUA if pk else HD.THEM, obj, ho=self.ho, gia_tri_cu=cu, gia_tri_moi=anh_chup(obj))
        messages.success(request, "Đã lưu.")
        return redirect("ho-so")


class PhuongPhapView(ChuHoMixin, View):
    """UC12: chọn phương pháp tính thuế TNCN theo năm."""

    def _trang(self, request, nam, form=None):
        hien_tai = PhuongPhapNam.objects.filter(ho=self.ho, nam=nam).first()
        duoc_phep, giai_thich = phuong_phap_duoc_phep(self.ho, nam)
        da_chot = self._da_chot(nam)
        form = form or PhuongPhapForm(duoc_phep=duoc_phep, initial={
            "phuong_phap": hien_tai.phuong_phap if hien_tai else duoc_phep[0],
            "tren_nguong_tu_dau_nam": hien_tai.tren_nguong_tu_dau_nam if hien_tai else True,
        })
        return render(request, "hokd/phuong_phap.html", {
            "nam": nam, "form": form, "hien_tai": hien_tai, "giai_thich": giai_thich, "da_chot": da_chot,
            "lich_su": self.ho.phuong_phap_nam.select_related("nguoi_chon"), "nam_truoc": nam - 1, "nam_sau": nam + 1,
        })

    def _da_chot(self, nam):
        # Kỳ mở lại cũng tính: năm đã từng chốt thì không đổi phương pháp.
        return KyThue.objects.filter(ho=self.ho, nam=nam, trang_thai__in=("DA_CHOT", "MO_LAI")).exists()

    def _nam(self, nam):
        nam = nam or timezone.localdate().year
        if not 2026 <= nam <= 2100:
            raise Http404
        return nam

    def get(self, request, nam=None):
        return self._trang(request, self._nam(nam))

    def post(self, request, nam=None):
        nam = self._nam(nam)
        if self._da_chot(nam):
            messages.error(request, f"Năm {nam} đã có kỳ được chốt nên không đổi được phương pháp.")
            return redirect("phuong-phap", nam=nam)
        form = PhuongPhapForm(request.POST, duoc_phep=phuong_phap_duoc_phep(self.ho, nam)[0])
        if not form.is_valid():
            return self._trang(request, nam, form)
        cu = PhuongPhapNam.objects.filter(ho=self.ho, nam=nam).first()
        gia_tri_cu = anh_chup(cu)
        obj, _ = PhuongPhapNam.objects.update_or_create(ho=self.ho, nam=nam, defaults={**form.cleaned_data, "nguoi_chon": request.user})
        ghi_nhat_ky(request.user, HD.SUA if cu else HD.THEM, obj, ho=self.ho, gia_tri_cu=gia_tri_cu, gia_tri_moi=anh_chup(obj))
        messages.success(request, f"Đã lưu phương pháp tính thuế năm {nam}.")
        return redirect("phuong-phap", nam=nam)
