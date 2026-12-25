from datetime import date

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View
from django.views.generic import TemplateView

from nhatky.models import NhatKy
from nhatky.services import ghi_nhat_ky
from thamso.services import lay_gia_tri
from thue.hien_thi import cac_quy_trong_nam, viec_can_lam
from thue.services import doanh_thu_luy_ke

from .forms import ChuHoForm, GioiHanForm, NguoiGhiSoForm
from .models import NguoiDung
from .permissions import ChuHoMixin, QuanTriMixin


class TrangChuView(LoginRequiredMixin, TemplateView):
    """Trang chủ: doanh thu lũy kế so với ngưỡng, việc cần làm, tình trạng các quý trong năm."""

    template_name = "home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        ho = user.ho_kinh_doanh
        hom_nay = timezone.localdate()
        ctx["nam"] = hom_nay.year
        if ho is None:
            return ctx
        ctx["ho"] = ho
        gioi_han = user.dia_diem_gioi_han()
        ctx["gan_day"] = ho.giao_dich.filter(da_huy=False).select_related("nganh", "dia_diem")
        if gioi_han is not None:  # không để lộ doanh thu các địa điểm khác
            ctx["gan_day"] = ctx["gan_day"].filter(dia_diem_id__in=gioi_han)[:5]
            ctx["bi_gioi_han"] = True
            return ctx
        ctx["gan_day"] = ctx["gan_day"][:5]

        luy_ke = doanh_thu_luy_ke(ho, date(hom_nay.year, 1, 1), date(hom_nay.year, 12, 31))
        nguong_1 = lay_gia_tri("NGUONG_KHONG_CHIU_THUE", hom_nay, mac_dinh=None)
        nguong_3 = lay_gia_tri("NGUONG_TREN_NHOM_2", hom_nay, mac_dinh=None)
        ctx.update(
            luy_ke=luy_ke,
            nguong_1=nguong_1,
            nguong_3=nguong_3,
            phan_tram=min(100, round(luy_ke * 100 / nguong_3)) if nguong_1 and nguong_3 else None,
        )
        if nguong_1 and nguong_3:
            ctx.update(moc_1=round(nguong_1 * 100 / nguong_3), con_den_1=nguong_1 - luy_ke, con_den_3=nguong_3 - luy_ke)
        if user.la_chu_ho:
            ctx["thong_bao"] = ho.thong_bao.filter(da_doc=False)[:5]

        if nguong_1:  # hệ thống mới cài có thể chưa có tham số
            cac_quy = cac_quy_trong_nam(ho, hom_nay.year, hom_nay)
            # Đầu năm vẫn phải nhắc quý 4 năm trước (hạn cuối tháng 1).
            nam_truoc = cac_quy_trong_nam(ho, hom_nay.year - 1, hom_nay) if hom_nay.year > 2026 else []
            ctx.update(
                cac_quy=cac_quy,
                viec=viec_can_lam(ho, nam_truoc + cac_quy, hom_nay, user.la_chu_ho),
                thue={k: sum(q[k] or 0 for q in cac_quy) for k in ("phai_nop", "da_nop", "con_lai")},
            )

        gd = ho.giao_dich.filter(da_huy=False, ngay_phat_sinh__year=hom_nay.year).order_by()
        tong = {h["ngay_phat_sinh__month"]: h["t"] for h in gd.values("ngay_phat_sinh__month").annotate(t=Sum("so_tien"))}
        cao_nhat = max(tong.values(), default=0)
        ctx["thang"] = [{"so": t, "tong": tong.get(t, 0), "cao": round(tong.get(t, 0) * 100 / cao_nhat) if cao_nhat else 0} for t in range(1, 13)]
        ctx["thang_cao_nhat"] = max(ctx["thang"], key=lambda t: t["tong"]) if cao_nhat else None
        return ctx


class ChuHoListView(QuanTriMixin, View):
    """UC03: cấp, khóa, mở khóa tài khoản chủ hộ."""

    def _trang(self, request, form):
        ds = NguoiDung.objects.filter(vai_tro=NguoiDung.VaiTro.CHU_HO).select_related("ho_kinh_doanh").order_by("username")
        return render(request, "accounts/chu_ho.html", {"ds": ds, "form": form})

    def get(self, request):
        return self._trang(request, ChuHoForm())

    def post(self, request):
        form = ChuHoForm(request.POST)
        if not form.is_valid():
            return self._trang(request, form)
        u = form.save()
        ghi_nhat_ky(request.user, NhatKy.HanhDong.THEM, u, gia_tri_moi={"username": u.username, "vai_tro": u.vai_tro})
        messages.success(request, f"Đã cấp tài khoản chủ hộ {u.username}.")
        return redirect("chu-ho")


def _dao_trang_thai(request, u, ho=None):
    u.is_active = not u.is_active
    u.save(update_fields=["is_active"])
    ghi_nhat_ky(request.user, NhatKy.HanhDong.SUA, u, ho=ho, gia_tri_moi={"username": u.username, "is_active": u.is_active},
                ghi_chu="Mở khóa tài khoản" if u.is_active else "Khóa tài khoản")
    messages.success(request, f"Đã {'mở khóa' if u.is_active else 'khóa'} tài khoản {u.username}.")


class ChuHoKhoaView(QuanTriMixin, View):
    def post(self, request, pk):
        _dao_trang_thai(request, get_object_or_404(NguoiDung, pk=pk, vai_tro=NguoiDung.VaiTro.CHU_HO))
        return redirect("chu-ho")


class GhiSoListView(ChuHoMixin, View):
    """UC05: ủy quyền người ghi sổ."""

    def _trang(self, request, form):
        ds = self.ho.nguoi_dung.filter(vai_tro=NguoiDung.VaiTro.NGUOI_GHI_SO).prefetch_related("dia_diem_duoc_phep")
        return render(request, "accounts/ghi_so.html", {"ds": ds, "form": form})

    def get(self, request):
        return self._trang(request, NguoiGhiSoForm(ho=self.ho))

    def post(self, request):
        form = NguoiGhiSoForm(request.POST, ho=self.ho)
        if not form.is_valid():
            return self._trang(request, form)
        u = form.save()
        ghi_nhat_ky(request.user, NhatKy.HanhDong.THEM, u, ho=self.ho,
                    gia_tri_moi={"username": u.username, "dia_diem": [str(d) for d in u.dia_diem_duoc_phep.all()]})
        messages.success(request, f"Đã ủy quyền cho {u.username}.")
        return redirect("ghi-so")


class GhiSoSuaView(ChuHoMixin, View):
    def dispatch(self, request, *args, pk, **kwargs):
        self.pk = pk
        return super().dispatch(request, *args, **kwargs)

    def _u(self):
        return get_object_or_404(self.ho.nguoi_dung, pk=self.pk, vai_tro=NguoiDung.VaiTro.NGUOI_GHI_SO)

    def get(self, request):
        return render(request, "form.html", {"form": GioiHanForm(instance=self._u(), ho=self.ho), "tieu_de": "Sửa quyền người ghi sổ", "quay_lai": "ghi-so"})

    def post(self, request):
        u = self._u()
        cu = [str(d) for d in u.dia_diem_duoc_phep.all()]
        form = GioiHanForm(request.POST, instance=u, ho=self.ho)
        if not form.is_valid():
            return render(request, "form.html", {"form": form, "tieu_de": "Sửa quyền người ghi sổ", "quay_lai": "ghi-so"})
        form.save()
        ghi_nhat_ky(request.user, NhatKy.HanhDong.SUA, u, ho=self.ho, gia_tri_cu={"dia_diem": cu},
                    gia_tri_moi={"dia_diem": [str(d) for d in u.dia_diem_duoc_phep.all()]}, ghi_chu=u.username)
        messages.success(request, "Đã cập nhật quyền.")
        return redirect("ghi-so")


class GhiSoKhoaView(ChuHoMixin, View):
    def post(self, request, pk):
        _dao_trang_thai(request, get_object_or_404(self.ho.nguoi_dung, pk=pk, vai_tro=NguoiDung.VaiTro.NGUOI_GHI_SO), self.ho)
        return redirect("ghi-so")
