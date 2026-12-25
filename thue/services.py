"""Nghiệp vụ thuế: tổng hợp lũy kế (UC16), tính quý (UC13), chốt/mở kỳ (UC14), đối chiếu năm (UC15)."""
import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.utils import timezone

from hokd.models import NganhNgheHo, PhuongPhapNam
from nhatky.models import NhatKy
from nhatky.services import ghi_nhat_ky
from thamso.models import PhienBanThamSo
from thamso.services import ThieuThamSo

from . import engine
from .lich import cuoi_quy, dau_quy, han_nop_quy
from .models import ChiTietKetQua, KetQuaThue, KyThue, NopThue

KHONG = Decimal("0")
TT = KyThue.TrangThai


class LoiNghiepVu(Exception):
    """Vi phạm điều kiện nghiệp vụ; thông điệp hiển thị được cho người dùng."""


class BoThamSo:
    """Tra cứu tham số có bộ nhớ đệm và ghi lại mọi phiên bản đã dùng (NFR02, NFR07)."""

    def __init__(self):
        self._pb = {}
        self.da_dung = {}

    def lay(self, ma, ngay, mac_dinh=None):
        if ma not in self._pb:
            self._pb[ma] = list(PhienBanThamSo.objects.filter(tham_so__ma=ma).order_by("-hieu_luc_tu"))
        for pb in self._pb[ma]:
            if pb.hieu_luc_tu <= ngay and (pb.hieu_luc_den is None or pb.hieu_luc_den >= ngay):
                self.da_dung[(ma, pb.pk)] = pb
                return pb.gia_tri
        if mac_dinh is None:
            raise ThieuThamSo(ma, ngay)
        return mac_dinh

    def ban_chup(self):
        return [
            {
                "id": pb.pk,
                "ma": ma,
                "gia_tri": format(pb.gia_tri.normalize(), "f"),
                "hieu_luc_tu": pb.hieu_luc_tu.isoformat(),
                "hieu_luc_den": pb.hieu_luc_den.isoformat() if pb.hieu_luc_den else None,
                "can_cu": pb.can_cu,
            }
            for (ma, _), pb in sorted(self.da_dung.items(), key=lambda x: (x[0][0], x[1].hieu_luc_tu))
        ]


def doanh_thu_luy_ke(ho, tu: date, den: date) -> Decimal:
    return (
        ho.giao_dich.filter(da_huy=False, ngay_phat_sinh__range=(tu, den)).aggregate(t=Sum("so_tien"))["t"] or KHONG
    )


def tong_hop_doanh_thu(ho, tu: date, den: date, tham_so: BoThamSo):
    """UC16: gộp doanh thu theo (địa điểm, ngành, bộ tỷ lệ). Tỷ lệ lấy theo ngày phát sinh giao dịch."""
    nganh = {n.pk: n for n in NganhNgheHo.objects.filter(ho=ho).select_related("nhom_nganh")}
    gop = defaultdict(lambda: [KHONG] * 4)
    hang = (
        ho.giao_dich.filter(da_huy=False, ngay_phat_sinh__range=(tu, den))
        .order_by()
        .values("ngay_phat_sinh", "dia_diem_id", "nganh_id", "kenh_ban")
        .annotate(t=Sum("so_tien"), g=Sum("thue_gtgt_san_khau_tru"), c=Sum("thue_tncn_san_khau_tru"))
    )
    for h in hang:
        n, ngay = nganh[h["nganh_id"]], h["ngay_phat_sinh"]
        khoa = (
            h["dia_diem_id"],
            n.pk,
            tham_so.lay(n.nhom_nganh.ma_tham_so_gtgt, ngay),
            tham_so.lay("HE_SO_GIAM_GTGT", ngay, mac_dinh=Decimal("1")) if n.thuoc_dien_giam_gtgt else Decimal("1"),
            tham_so.lay(n.nhom_nganh.ma_tham_so_tncn, ngay),
        )
        o = gop[khoa]
        o[0] += h["t"]
        if h["kenh_ban"] == "SAN_TMDT":
            o[1] += h["t"]
            o[2] += h["g"]
            o[3] += h["c"]
    return [engine.DongDoanhThu(*khoa, *o) for khoa, o in sorted(gop.items())]


@dataclass
class KetQuaQuy:
    """Kết quả tính một quý, chưa ghi CSDL."""

    truong: dict
    tinh: engine.KetQuaTinh
    tham_so: list

    def dau_van_tay(self):
        """Băm toàn bộ kết quả và tham số. Dữ liệu, ngành nghề hay tham số đổi thì giá trị này đổi."""
        dl = [sorted((k, str(v)) for k, v in self.truong.items()), [repr(d) for d in self.tinh.dong], self.tham_so]
        return hashlib.sha256(json.dumps(dl, ensure_ascii=False).encode()).hexdigest()


def _kiem_tra_dieu_kien(ho, nam, quy):
    pp = PhuongPhapNam.objects.filter(ho=ho, nam=nam).first()
    if pp is None:
        raise LoiNghiepVu(f"Chưa chọn phương pháp tính thuế TNCN cho năm {nam}. Hãy chọn phương pháp trước.")
    if pp.phuong_phap != PhuongPhapNam.PhuongPhap.TY_LE_DOANH_THU:
        raise LoiNghiepVu("Phương pháp thu nhập tính thuế chưa được hỗ trợ tính toán trong phiên bản hiện tại.")
    ky = dict(KyThue.objects.filter(ho=ho, nam=nam, quy__lt=quy).values_list("quy", "trang_thai"))
    for q in range(1, quy):
        if ky.get(q) == TT.DA_CHOT:
            continue
        co_gd = ho.giao_dich.filter(da_huy=False, ngay_phat_sinh__range=(dau_quy(nam, q), cuoi_quy(nam, q))).exists()
        if co_gd or ky.get(q) == TT.MO_LAI:
            raise LoiNghiepVu(f"Quý {q}/{nam} chưa chốt. Hãy tính và chốt quý {q} trước.")
    return pp


def tinh_quy(ho, nam: int, quy: int) -> KetQuaQuy:
    """UC13 bước 2–6. Không ghi CSDL."""
    pp = _kiem_tra_dieu_kien(ho, nam, quy)
    ts = BoThamSo()
    dau_nam, dau, cuoi = date(nam, 1, 1), dau_quy(nam, quy), cuoi_quy(nam, quy)
    nguong_1 = ts.lay("NGUONG_KHONG_CHIU_THUE", cuoi)
    nguong_3 = ts.lay("NGUONG_TREN_NHOM_2", cuoi)
    muc_tru_nam = ts.lay("MUC_TRU_TNCN_NAM", cuoi)

    truoc = KetQuaThue.objects.filter(
        ky__ho=ho, ky__nam=nam, ky__quy__lt=quy, trang_thai=KetQuaThue.TrangThai.DA_CHOT
    )
    da_co_nghia_vu = truoc.filter(co_nghia_vu=True).exists()
    da_tru = truoc.aggregate(t=Sum("muc_tru_da_dung_trong_ky"))["t"] or KHONG
    luy_ke = doanh_thu_luy_ke(ho, dau_nam, cuoi)
    co_nghia_vu = pp.tren_nguong_tu_dau_nam or da_co_nghia_vu or luy_ke > nguong_1

    # Quý đầu tiên phát sinh nghĩa vụ: tính trên doanh thu lũy kế từ đầu năm (UC13-2b).
    tu_ngay = dau if da_co_nghia_vu else dau_nam
    dong = tong_hop_doanh_thu(ho, tu_ngay, cuoi, ts) if co_nghia_vu else []
    con_lai = muc_tru_nam - da_tru
    tinh = engine.tinh_thue(dong, con_lai)
    truong = {
        "co_nghia_vu": co_nghia_vu,
        "tinh_tu_ngay": tu_ngay if co_nghia_vu else dau,
        "vuot_nhom_2": luy_ke > nguong_3,
        "tong_doanh_thu": doanh_thu_luy_ke(ho, dau, cuoi),
        "doanh_thu_san_khau_tru": sum((d.doanh_thu_san for d in dong), KHONG),
        "doanh_thu_luy_ke_nam": luy_ke,
        "muc_tru_da_dung_trong_ky": tinh.tong("muc_tru"),
        "muc_tru_con_lai": tinh.muc_tru_con_lai,
        "thue_gtgt": tinh.tong("thue_gtgt"),
        "thue_tncn": tinh.tong("thue_tncn"),
        "thue_gtgt_san_khau_tru": sum((d.gtgt_san for d in dong), KHONG),
        "thue_tncn_san_khau_tru": sum((d.tncn_san for d in dong), KHONG),
        "tncn_nop_thua": tinh.tong("tncn_nop_thua"),
    }
    return KetQuaQuy(truong, tinh, ts.ban_chup())


@transaction.atomic
def tinh_va_luu(ho, nam: int, quy: int, nguoi_dung) -> KetQuaThue:
    """UC13: tính và lưu kết quả ở trạng thái tạm tính."""
    ky, _ = KyThue.objects.get_or_create(ho=ho, nam=nam, quy=quy)
    if ky.trang_thai == TT.DA_CHOT:
        raise LoiNghiepVu(f"Quý {quy}/{nam} đã chốt. Mở lại kỳ nếu cần tính lại.")
    kq = tinh_quy(ho, nam, quy)
    ky.ket_qua.filter(trang_thai=KetQuaThue.TrangThai.TAM_TINH).delete()
    cu = ky.ket_qua.order_by("-phien_ban").first()
    ban_ghi = KetQuaThue.objects.create(
        ky=ky,
        phien_ban=(cu.phien_ban if cu else 0) + 1,
        trang_thai=KetQuaThue.TrangThai.TAM_TINH,
        tham_so_ap_dung=kq.tham_so,
        nguoi_tao=nguoi_dung,
        **kq.truong,
    )
    ChiTietKetQua.objects.bulk_create(
        ChiTietKetQua(
            ket_qua=ban_ghi,
            dia_diem_id=d.dong.dia_diem_id,
            nganh_id=d.dong.nganh_id,
            doanh_thu=d.dong.doanh_thu,
            doanh_thu_tu_khai=d.doanh_thu_tu_khai,
            ty_le_gtgt=d.dong.ty_le_gtgt,
            he_so_giam=d.dong.he_so_giam,
            thue_gtgt=d.thue_gtgt,
            muc_tru_phan_bo=d.muc_tru,
            doanh_thu_tinh_tncn=d.doanh_thu_tinh_tncn,
            thue_suat_tncn=d.dong.thue_suat_tncn,
            tncn_phat_sinh=d.tncn_phat_sinh,
            tncn_san_khau_tru=d.dong.tncn_san,
            thue_tncn=d.thue_tncn,
        )
        for d in kq.tinh.dong
    )
    if ky.trang_thai != TT.MO_LAI:  # kỳ mở lại giữ trạng thái để vẫn sửa được giao dịch
        ky.trang_thai = TT.TAM_TINH
    ky.han_nop = han_nop_quy(nam, quy)
    ky.dau_van_tay_du_lieu = kq.dau_van_tay()
    ky.save()
    ghi_nhat_ky(
        nguoi_dung, NhatKy.HanhDong.TINH, ky, ho=ho,
        gia_tri_moi={"thue_gtgt": ban_ghi.thue_gtgt, "thue_tncn": ban_ghi.thue_tncn},
        ghi_chu=f"Quý {quy}/{nam}",
    )
    return ban_ghi


def can_tinh_lai(ky: KyThue) -> bool:
    """Kết quả tạm tính đã cũ so với dữ liệu hoặc tham số hiện tại (UC02-6, UC14-4a)."""
    try:
        return tinh_quy(ky.ho, ky.nam, ky.quy).dau_van_tay() != ky.dau_van_tay_du_lieu
    except (LoiNghiepVu, ThieuThamSo):
        return True


def ket_qua_hien_hanh(ky: KyThue):
    """Kết quả đang dùng: bản đã chốt, hoặc bản tạm tính nếu chưa chốt."""
    return ky.ket_qua.exclude(trang_thai=KetQuaThue.TrangThai.LICH_SU).order_by("-phien_ban").first()


@transaction.atomic
def chot_ky(ky: KyThue, nguoi_dung, hom_nay: date | None = None):
    """UC14 luồng chính. Trả về danh sách quý sau đã chốt cần xem lại (nếu có)."""
    ky = KyThue.objects.select_for_update().get(pk=ky.pk)
    kq = ky.ket_qua.filter(trang_thai=KetQuaThue.TrangThai.TAM_TINH).first()
    if ky.trang_thai == TT.DA_CHOT:
        raise LoiNghiepVu("Kỳ này đã chốt.")
    if kq is None:
        raise LoiNghiepVu("Kỳ chưa có kết quả tính thuế. Hãy tính thuế trước khi chốt.")
    if cuoi_quy(ky.nam, ky.quy) >= (hom_nay or timezone.localdate()):
        raise LoiNghiepVu(f"Quý {ky.quy}/{ky.nam} chưa kết thúc nên chưa chốt được.")
    if can_tinh_lai(ky):
        raise LoiNghiepVu("Dữ liệu hoặc tham số đã thay đổi sau lần tính gần nhất. Hãy tính lại rồi chốt.")
    cu = ban_chot_truoc(ky)
    kq.trang_thai = KetQuaThue.TrangThai.DA_CHOT
    kq.save(update_fields=["trang_thai"])
    ky.trang_thai, ky.ngay_chot, ky.nguoi_chot = TT.DA_CHOT, timezone.now(), nguoi_dung
    ky.save()
    ghi_nhat_ky(
        nguoi_dung, NhatKy.HanhDong.CHOT, ky, ho=ky.ho,
        gia_tri_cu={"thue_gtgt": cu.thue_gtgt, "thue_tncn": cu.thue_tncn} if cu else None,
        gia_tri_moi={"thue_gtgt": kq.thue_gtgt, "thue_tncn": kq.thue_tncn},
        ghi_chu=f"Quý {ky.quy}/{ky.nam}",
    )
    # Chỉ các yếu tố chuyển tiếp sang quý sau mới buộc xem lại quý sau.
    if cu and (cu.muc_tru_da_dung_trong_ky, cu.co_nghia_vu, cu.tong_doanh_thu) != (
        kq.muc_tru_da_dung_trong_ky, kq.co_nghia_vu, kq.tong_doanh_thu,
    ):
        return list(
            KyThue.objects.filter(ho=ky.ho, nam=ky.nam, quy__gt=ky.quy, trang_thai=TT.DA_CHOT)
            .order_by("quy").values_list("quy", flat=True)
        )
    return []


@transaction.atomic
def mo_lai_ky(ky: KyThue, nguoi_dung, ly_do: str):
    """UC14-1a: mở lại kỳ để khai bổ sung; bản đã chốt chuyển thành lịch sử."""
    ly_do = (ly_do or "").strip()
    if ky.trang_thai != TT.DA_CHOT:
        raise LoiNghiepVu("Chỉ mở lại được kỳ đã chốt.")
    if not ly_do:
        raise LoiNghiepVu("Phải nhập lý do mở lại kỳ.")
    ky.ket_qua.filter(trang_thai=KetQuaThue.TrangThai.DA_CHOT).update(
        trang_thai=KetQuaThue.TrangThai.LICH_SU, ly_do=ly_do
    )
    ky.trang_thai, ky.ngay_chot, ky.nguoi_chot = TT.MO_LAI, None, None
    ky.save()
    ghi_nhat_ky(nguoi_dung, NhatKy.HanhDong.MO_LAI, ky, ho=ky.ho, ghi_chu=f"Quý {ky.quy}/{ky.nam}: {ly_do}"[:500])


def ban_chot_truoc(ky: KyThue):
    return ky.ket_qua.filter(trang_thai=KetQuaThue.TrangThai.LICH_SU).order_by("-phien_ban").first()


def cong_no(ky: KyThue, gioi_han=None):
    """Phải nộp, đã nộp, còn lại theo sắc thuế của một kỳ (UC10). `gioi_han`: các địa điểm được phép xem."""
    kq = ket_qua_hien_hanh(ky)
    ct = ChiTietKetQua.objects.filter(ket_qua=kq) if kq else ChiTietKetQua.objects.none()
    nop = NopThue.objects.filter(ky=ky, da_huy=False)
    if gioi_han is not None:
        ct, nop = ct.filter(dia_diem_id__in=gioi_han), nop.filter(dia_diem_id__in=gioi_han)
    phai = ct.aggregate(GTGT=Sum("thue_gtgt"), TNCN=Sum("thue_tncn"))
    da = nop.aggregate(GTGT=Sum("so_tien", filter=Q(sac_thue="GTGT")), TNCN=Sum("so_tien", filter=Q(sac_thue="TNCN")))
    ds = []
    for ma, ten in NopThue.SacThue.choices:
        p, d = phai[ma] or KHONG, da[ma] or KHONG
        ds.append({"ma": ma, "ten": ten, "phai_nop": p, "da_nop": d, "con_lai": p - d})
    return ds


def doi_chieu_nam(ho, nam: int):
    """UC15: so sánh thuế phải nộp cả năm với tổng đã nộp (tự nộp và sàn khấu trừ)."""
    ts = BoThamSo()
    dau, cuoi = date(nam, 1, 1), date(nam, 12, 31)
    luy_ke = doanh_thu_luy_ke(ho, dau, cuoi)
    chiu_thue = luy_ke > ts.lay("NGUONG_KHONG_CHIU_THUE", cuoi)
    dong = tong_hop_doanh_thu(ho, dau, cuoi, ts)
    tinh = engine.tinh_thue(dong, ts.lay("MUC_TRU_TNCN_NAM", cuoi))
    phai = {
        "GTGT": sum((engine.lam_tron(d.doanh_thu * d.ty_le_gtgt * d.he_so_giam) for d in dong), KHONG),
        "TNCN": tinh.tong("tncn_phat_sinh"),
    }
    san = {"GTGT": sum((d.gtgt_san for d in dong), KHONG), "TNCN": sum((d.tncn_san for d in dong), KHONG)}
    ds = []
    for ma, ten in NopThue.SacThue.choices:
        tu_nop = NopThue.objects.filter(ho=ho, ky__nam=nam, sac_thue=ma, da_huy=False).aggregate(t=Sum("so_tien"))["t"] or KHONG
        p = phai[ma] if chiu_thue else KHONG
        lech = tu_nop + san[ma] - p
        ds.append({"ten": ten, "phai_nop": p, "tu_nop": tu_nop, "san": san[ma],
                   "thieu": max(-lech, KHONG), "thua": max(lech, KHONG)})
    return {"luy_ke": luy_ke, "chiu_thue": chiu_thue, "dong": ds}
