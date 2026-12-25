from datetime import date

from django.contrib import messages
from django.db import transaction
from django.db.models import Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from accounts.permissions import ChuHoMixin, HoKinhDoanhMixin
from hokd.models import PhuongPhapNam
from nhatky.models import NhatKy
from nhatky.services import anh_chup, ghi_nhat_ky
from thamso.services import ThieuThamSo

from . import services as sv
from .forms import NopThueForm
from .hien_thi import cac_quy_trong_nam, tinh_trang_quy
from .lich import cuoi_quy, dau_quy, han_nop_quy
from .models import ChiTietKetQua, KyThue, NopThue
from .so_s2a import lap_so, xuat_excel


def _nam(request):
    s = request.GET.get("nam", "")
    return int(s) if s.isdigit() and 2026 <= int(s) <= 2100 else timezone.localdate().year


def _kiem_quy(nam, quy):
    if not (2026 <= nam <= 2100 and 1 <= quy <= 4):
        raise Http404


class DanhSachKyView(ChuHoMixin, View):
    def get(self, request):
        nam = _nam(request)
        ds = cac_quy_trong_nam(self.ho, nam, timezone.localdate())
        for d in ds:
            d["doanh_thu"] = sv.doanh_thu_luy_ke(self.ho, dau_quy(nam, d["quy"]), cuoi_quy(nam, d["quy"]))
        return render(request, "thue/danh_sach.html", {
            "nam": nam, "nam_truoc": nam - 1, "nam_sau": nam + 1, "ds": ds,
            "pp": PhuongPhapNam.objects.filter(ho=self.ho, nam=nam).first(),
        })


class QuyView(ChuHoMixin, View):
    """UC13, UC14: xem kết quả quý, trình bày theo cấu trúc Mẫu 01/CNKD."""

    def get(self, request, nam, quy):
        _kiem_quy(nam, quy)
        ky = KyThue.objects.filter(ho=self.ho, nam=nam, quy=quy).first()
        kq = sv.ket_qua_hien_hanh(ky) if ky else None
        ctx = {
            "nam": nam, "quy": quy, "ky": ky, "kq": kq, "han": han_nop_quy(nam, quy),
            "da_ket_thuc": cuoi_quy(nam, quy) < timezone.localdate(),
            "tt": tinh_trang_quy(self.ho, nam, quy, timezone.localdate(), ky),
        }
        if kq:
            chi_tiet = list(kq.chi_tiet.select_related("dia_diem", "nganh__nhom_nganh").order_by("dia_diem_id", "nganh__nhom_nganh__thu_tu", "nganh_id"))
            theo_dd = {}
            for c in chi_tiet:
                o = theo_dd.setdefault(c.dia_diem_id, {"dia_diem": c.dia_diem, "dong": [], "doanh_thu": 0, "gtgt": 0, "tncn": 0})
                o["dong"].append(c)
                o["doanh_thu"] += c.doanh_thu
                o["gtgt"] += c.thue_gtgt
                o["tncn"] += c.thue_tncn
            cu = sv.ban_chot_truoc(ky)
            ctx.update(
                theo_dia_diem=theo_dd.values(), cong_no=sv.cong_no(ky), cu=cu,
                can_tinh_lai=kq.trang_thai == kq.TrangThai.TAM_TINH and sv.can_tinh_lai(ky),
                tinh_luy_ke=kq.co_nghia_vu and kq.tinh_tu_ngay and kq.tinh_tu_ngay < dau_quy(nam, quy),
                lech={"gtgt": kq.thue_gtgt - cu.thue_gtgt, "tncn": kq.thue_tncn - cu.thue_tncn} if cu else None,
            )
        # Bước đang làm: 1 Tính, 2 Kiểm tra, 4 Nộp; 5 là đã xong. Bước 3 (Chốt) làm ngay sau khi kiểm tra.
        if not kq or ctx.get("can_tinh_lai"):
            buoc = 1
        elif kq.trang_thai == kq.TrangThai.TAM_TINH:
            buoc = 2
        else:
            buoc = 4 if ctx["tt"]["con_lai"] else 5
        ctx["cac_buoc"] = [(i, ten, "xong" if i < buoc else "dang" if i == buoc else "") for i, ten in enumerate(("Tính", "Kiểm tra", "Chốt", "Nộp"), 1)]
        return render(request, "thue/quy.html", ctx)


class ThaoTacKyView(ChuHoMixin, View):
    """Tính, chốt, mở lại kỳ."""

    def post(self, request, nam, quy, viec):
        _kiem_quy(nam, quy)
        try:
            if viec == "tinh":
                sv.tinh_va_luu(self.ho, nam, quy, request.user)
                messages.success(request, "Đã tính thuế. Kiểm tra số liệu rồi chốt kỳ.")
            else:
                ky = get_object_or_404(KyThue, ho=self.ho, nam=nam, quy=quy)
                if viec == "chot":
                    sau = sv.chot_ky(ky, request.user)
                    messages.success(request, f"Đã chốt quý {quy}/{nam}. Giao dịch của quý đã bị khóa.")
                    if sau:
                        messages.warning(request, "Số liệu chuyển tiếp đã thay đổi. Cần mở lại, tính lại và chốt lại quý: " + ", ".join(map(str, sau)) + ".")
                else:
                    sv.mo_lai_ky(ky, request.user, request.POST.get("ly_do", "")[:400])
                    messages.success(request, f"Đã mở lại quý {quy}/{nam} để khai bổ sung.")
        except (sv.LoiNghiepVu, ThieuThamSo) as e:
            messages.error(request, str(e))
        return redirect("quy", nam=nam, quy=quy)


class DoiChieuView(ChuHoMixin, View):
    """UC15."""

    def get(self, request):
        nam = _nam(request)
        ctx = {"nam": nam, "nam_truoc": nam - 1, "nam_sau": nam + 1, "da_het_nam": date(nam, 12, 31) < timezone.localdate()}
        pp = PhuongPhapNam.objects.filter(ho=self.ho, nam=nam).first()
        if pp and pp.phuong_phap != PhuongPhapNam.PhuongPhap.TY_LE_DOANH_THU:
            messages.error(request, "Đối chiếu năm chỉ hỗ trợ phương pháp thuế suất × doanh thu.")
        else:
            try:
                ctx["kq"] = sv.doi_chieu_nam(self.ho, nam)
            except ThieuThamSo as e:
                messages.error(request, str(e))
        return render(request, "thue/doi_chieu.html", ctx)


class NopThueView(HoKinhDoanhMixin, View):
    """UC10."""

    def _trang(self, request, form):
        ds = self.loc_dia_diem(self.ho.nop_thue.select_related("ky__ho", "dia_diem"))
        ky = [(k, sv.cong_no(k, self.gioi_han)) for k in self.ho.ky_thue.exclude(trang_thai="CHUA_TINH")[:8]]
        return render(request, "thue/nop_thue.html", {"form": form, "ds": ds, "cac_ky": ky})

    def get(self, request):
        return self._trang(request, NopThueForm(instance=NopThue(ho=self.ho), gioi_han=self.gioi_han, initial={"ky": request.GET.get("ky")}))

    def post(self, request):
        form = NopThueForm(request.POST, instance=NopThue(ho=self.ho, nguoi_tao=request.user), gioi_han=self.gioi_han)
        if not form.is_valid():
            return self._trang(request, form)
        nt = form.save()
        ghi_nhat_ky(request.user, NhatKy.HanhDong.THEM, nt, gia_tri_moi=anh_chup(nt))
        messages.success(request, "Đã ghi nhận nộp thuế.")
        return redirect("nop-thue")


class HuyNopThueView(HoKinhDoanhMixin, View):
    @transaction.atomic
    def post(self, request, pk):
        nt = get_object_or_404(self.loc_dia_diem(self.ho.nop_thue.filter(da_huy=False)), pk=pk)
        ly_do = request.POST.get("ly_do", "").strip()[:400]
        if not ly_do:
            messages.error(request, "Phải nhập lý do hủy.")
        else:
            cu = anh_chup(nt)
            nt.da_huy = True
            nt.ghi_chu = f"{nt.ghi_chu} [Hủy: {ly_do}]".strip()[:500]
            nt.save()
            ghi_nhat_ky(request.user, NhatKy.HanhDong.HUY, nt, gia_tri_cu=cu, gia_tri_moi=anh_chup(nt), ghi_chu=ly_do)
            messages.success(request, "Đã hủy bản ghi nộp thuế.")
        return redirect("nop-thue")


class SoS2aView(HoKinhDoanhMixin, View):
    """UC11."""

    def get(self, request):
        nam, g = _nam(request), request.GET
        ds_dd = self.loc_dia_diem(self.ho.dia_diem.all(), "id")
        loai = g.get("loai") if g.get("loai") in ("thang", "quy", "nam") else "quy"
        toi_da = {"thang": 12, "quy": 4, "nam": 1}[loai]
        mac_dinh = {"thang": timezone.localdate().month, "quy": (timezone.localdate().month + 2) // 3, "nam": 1}[loai]
        so = int(g["so"]) if g.get("so", "").isdigit() and 1 <= int(g["so"]) <= toi_da else mac_dinh
        dd = ds_dd.filter(pk=g["dia_diem"]).first() if g.get("dia_diem", "").isdigit() else ds_dd.first()
        if dd is None:
            messages.warning(request, "Chưa có địa điểm kinh doanh để lập sổ.")
            return redirect("trang-chu")
        s = lap_so(self.ho, dd, nam, loai, so)
        if g.get("xuat") == "excel":
            r = HttpResponse(xuat_excel(s), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            r["Content-Disposition"] = f'attachment; filename="S2a-HKD_{nam}_{loai}{so if loai != "nam" else ""}_DD{dd.pk}.xlsx"'
            return r
        return render(request, "thue/so_s2a.html", {
            "s": s, "nam": nam, "loai": loai, "so": so, "dia_diem": dd, "ds_dia_diem": ds_dd, "query": g.urlencode(),
        })


class BaoCaoView(HoKinhDoanhMixin, View):
    """UC06: doanh thu, thuế phải nộp và đã nộp theo quý, ngành, địa điểm."""

    def get(self, request):
        nam = _nam(request)
        gd = self.loc_dia_diem(self.ho.giao_dich.filter(da_huy=False, ngay_phat_sinh__year=nam)).order_by()
        thang = {h["ngay_phat_sinh__month"]: h["t"] for h in gd.values("ngay_phat_sinh__month").annotate(t=Sum("so_tien"))}
        quy = []
        ky = {k.quy: k for k in KyThue.objects.filter(ho=self.ho, nam=nam)}
        for q in range(1, 5):
            cn = sv.cong_no(ky[q], self.gioi_han) if q in ky else []
            quy.append({
                "quy": q, "doanh_thu": sum(thang.get(t, 0) for t in range(3 * q - 2, 3 * q + 1)),
                "phai_nop": sum(d["phai_nop"] for d in cn), "da_nop": sum(d["da_nop"] for d in cn),
            })
        def gop(*truong):
            return list(gd.values(*truong).annotate(t=Sum("so_tien")).order_by("-t"))
        theo_nganh, theo_dd = gop("nganh__ten_nganh"), gop("dia_diem__ten")
        ct = ChiTietKetQua.objects.filter(ket_qua__ky__ho=self.ho, ket_qua__ky__nam=nam).exclude(ket_qua__trang_thai="LICH_SU")
        ct = self.loc_dia_diem(ct).order_by()
        for ds, ten in ((theo_nganh, "nganh__ten_nganh"), (theo_dd, "dia_diem__ten")):
            thue = {h[ten]: h["g"] + h["c"] for h in ct.values(ten).annotate(g=Sum("thue_gtgt"), c=Sum("thue_tncn"))}
            for h in ds:
                h["ten"], h["thue"] = h[ten], thue.get(h[ten], 0)
        return render(request, "thue/bao_cao.html", {
            "nam": nam, "nam_truoc": nam - 1, "nam_sau": nam + 1, "quy": quy, "theo_nganh": theo_nganh, "theo_dd": theo_dd,
            "tong": {k: sum(q[k] for q in quy) for k in ("doanh_thu", "phai_nop", "da_nop")},
            "bieu_do": {
                "thang": [float(thang.get(t, 0)) for t in range(1, 13)],
                "phai_nop": [float(q["phai_nop"]) for q in quy], "da_nop": [float(q["da_nop"]) for q in quy],
            },
        })
