from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from accounts.permissions import QuanTriMixin
from nhatky.models import NhatKy, ThongBao
from nhatky.services import anh_chup, ghi_nhat_ky, tao_thong_bao
from thue.lich import cuoi_quy
from thue.models import KetQuaThue, KyThue

from .forms import PhienBanForm
from .models import PhienBanThamSo, ThamSo
from .services import lay_phien_ban


def ky_da_chot_bi_anh_huong(pb: PhienBanThamSo):
    """UC02-3a: các kỳ đã chốt có tham số này và kết thúc trong thời gian hiệu lực của phiên bản mới."""
    ds = []
    for ky in KyThue.objects.filter(trang_thai=KyThue.TrangThai.DA_CHOT).select_related("ho"):
        cuoi = cuoi_quy(ky.nam, ky.quy)
        if cuoi < pb.hieu_luc_tu or (pb.hieu_luc_den and cuoi > pb.hieu_luc_den):
            continue
        kq = ky.ket_qua.filter(trang_thai=KetQuaThue.TrangThai.DA_CHOT).first()
        if kq and any(t["ma"] == pb.tham_so.ma for t in kq.tham_so_ap_dung):
            ds.append(ky)
    return ds


def da_dung_khi_chot(pb: PhienBanThamSo) -> bool:
    kq = KetQuaThue.objects.exclude(trang_thai=KetQuaThue.TrangThai.TAM_TINH).values_list("tham_so_ap_dung", flat=True)
    return any(t["id"] == pb.pk for ds in kq.iterator() for t in ds)


class DanhSachView(QuanTriMixin, View):
    def get(self, request):
        hom_nay = timezone.localdate()
        ds = [(t, lay_phien_ban(t.ma, hom_nay)) for t in ThamSo.objects.all()]
        return render(request, "thamso/danh_sach.html", {"ds": ds})


class ChiTietView(QuanTriMixin, View):
    """UC02: xem các phiên bản và thêm phiên bản mới."""

    def _trang(self, request, ts, form):
        return render(request, "thamso/chi_tiet.html", {"ts": ts, "ds": ts.phien_ban.select_related("nguoi_tao"), "form": form})

    def _ts(self, pk):
        return get_object_or_404(ThamSo, pk=pk)

    def get(self, request, pk):
        ts = self._ts(pk)
        return self._trang(request, ts, PhienBanForm(instance=PhienBanThamSo(tham_so=ts)))

    @transaction.atomic
    def post(self, request, pk):
        ts = self._ts(pk)
        form = PhienBanForm(request.POST, instance=PhienBanThamSo(tham_so=ts, nguoi_tao=request.user))
        if form.is_valid() and ts.phien_ban.filter(hieu_luc_tu=form.cleaned_data["hieu_luc_tu"]).exists():
            form.add_error("hieu_luc_tu", "Đã có phiên bản bắt đầu từ ngày này.")
        if not form.is_valid():
            return self._trang(request, ts, form)
        pb = form.save()
        ghi_nhat_ky(request.user, NhatKy.HanhDong.CAP_NHAT_THAM_SO, pb, gia_tri_moi=anh_chup(pb), ghi_chu=ts.ma)
        messages.success(request, "Đã lưu phiên bản mới. Kết quả tạm tính bị ảnh hưởng sẽ được đánh dấu cần tính lại.")
        ky = ky_da_chot_bi_anh_huong(pb)
        for k in ky:
            tao_thong_bao(
                k.ho, ThongBao.Loai.THAM_SO, f"THAM_SO-{pb.pk}-{k.nam}-Q{k.quy}", f"Quy định thay đổi ảnh hưởng quý {k.quy}/{k.nam}",
                f"Tham số {ts.ten} có giá trị mới hiệu lực từ {pb.hieu_luc_tu:%d/%m/%Y} ({pb.can_cu}). Quý {k.quy}/{k.nam} đã chốt "
                "theo giá trị cũ và không bị tự động sửa. Hãy xem xét mở lại kỳ để khai bổ sung.")
        if ky:
            messages.warning(request, f"Có {len(ky)} kỳ đã chốt bị ảnh hưởng; đã gửi thông báo cho chủ hộ.")
        return redirect("tham-so-chi-tiet", pk=pk)


class ThuHoiView(QuanTriMixin, View):
    """Xóa phiên bản nhập nhầm, chỉ khi chưa dùng cho kỳ nào đã chốt (UC02, yêu cầu đặc biệt)."""

    @transaction.atomic
    def post(self, request, pk):
        pb = get_object_or_404(PhienBanThamSo.objects.select_related("tham_so"), pk=pk)
        ts = pb.tham_so
        if da_dung_khi_chot(pb):
            messages.error(request, "Phiên bản đã dùng cho kỳ đã chốt nên không thu hồi được.")
        elif ts.phien_ban.count() == 1:
            messages.error(request, "Không thu hồi được phiên bản duy nhất của tham số.")
        elif ts.phien_ban.filter(hieu_luc_tu__gt=pb.hieu_luc_tu).exists():
            messages.error(request, "Chỉ thu hồi được phiên bản mới nhất.")
        else:
            cu = anh_chup(pb)
            mo_lai = pb.da_dong_phien_ban_truoc
            pb.delete()
            truoc = ts.phien_ban.order_by("-hieu_luc_tu").first()
            if mo_lai and truoc:
                PhienBanThamSo.objects.filter(pk=truoc.pk).update(hieu_luc_den=None)
            ghi_nhat_ky(request.user, NhatKy.HanhDong.HUY, "thamso.PhienBanThamSo", gia_tri_cu=cu, ghi_chu=f"Thu hồi phiên bản {ts.ma}")
            messages.success(request, "Đã thu hồi phiên bản.")
        return redirect("tham-so-chi-tiet", pk=ts.pk)
