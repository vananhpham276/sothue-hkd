"""Nhãn trạng thái của kỳ thuế và danh sách việc cần làm, dùng chung cho các màn hình."""
from hokd.models import PhuongPhapNam

from .lich import cuoi_quy, dau_quy, han_nop_quy
from .models import KyThue
from .services import cong_no, doanh_thu_luy_ke, ket_qua_hien_hanh


def con_phai_nop(no):
    """Nộp thừa sắc thuế này không bù cho sắc thuế khác."""
    return sum(max(d["con_lai"], 0) for d in no)


def nhan_ky(ky, kq, no, nam, quy, hom_nay):
    """(chữ, kiểu) của nhãn trạng thái; kiểu ứng với lớp CSS nhan-<kiểu>."""
    if dau_quy(nam, quy) > hom_nay:
        return "Chưa đến kỳ", "xam"
    if ky is not None and ky.trang_thai == KyThue.TrangThai.MO_LAI:
        return "Đang mở lại", "cho"
    if ky is None or kq is None:
        return "Chưa tính", "cho" if cuoi_quy(nam, quy) < hom_nay else "xam"
    if ky.trang_thai != KyThue.TrangThai.DA_CHOT:
        return "Tạm tính", "cho"
    if not kq.co_nghia_vu:
        return "Không phát sinh", "xam"
    if con_phai_nop(no) > 0:
        return ("Quá hạn", "tre") if han_nop_quy(nam, quy) < hom_nay else ("Chờ nộp", "cho")
    return "Đã nộp" if any(d["phai_nop"] for d in no) else "Không phải nộp", "xong"


def tinh_trang_quy(ho, nam, quy, hom_nay, ky=None):
    kq = ket_qua_hien_hanh(ky) if ky else None
    no = cong_no(ky) if kq else []
    chu, kieu = nhan_ky(ky, kq, no, nam, quy, hom_nay)
    han = han_nop_quy(nam, quy)
    return {
        "nam": nam, "quy": quy, "ky": ky, "kq": kq, "nhan": chu, "kieu": kieu, "han": han,
        "tre": (hom_nay - han).days, "con_ngay": (han - hom_nay).days,
        "da_ket_thuc": cuoi_quy(nam, quy) < hom_nay, "chua_den": dau_quy(nam, quy) > hom_nay,
        "phai_nop": sum(d["phai_nop"] for d in no), "da_nop": sum(d["da_nop"] for d in no),
        "con_lai": con_phai_nop(no) if kq else None,
    }


def cac_quy_trong_nam(ho, nam, hom_nay):
    ky = {k.quy: k for k in KyThue.objects.filter(ho=ho, nam=nam)}
    return [tinh_trang_quy(ho, nam, q, hom_nay, ky.get(q)) for q in range(1, 5)]


def viec_can_lam(ho, cac_quy, hom_nay, la_chu_ho):
    """Khoản còn phải nộp, quý chưa chốt và năm chưa chọn phương pháp. `cac_quy`: có thể gồm cả năm trước."""
    ds = []
    for q in cac_quy:
        if not q["da_ket_thuc"]:
            continue
        da_chot = q["ky"] is not None and q["ky"].trang_thai == KyThue.TrangThai.DA_CHOT
        if da_chot and q["con_lai"]:
            ds.append({"loai": "nop", **q})
        elif not da_chot and la_chu_ho and doanh_thu_luy_ke(ho, dau_quy(q["nam"], q["quy"]), cuoi_quy(q["nam"], q["quy"])):
            ds.append({"loai": "chot", **q})
    ds.sort(key=lambda v: v["han"])
    if la_chu_ho and not PhuongPhapNam.objects.filter(ho=ho, nam=hom_nay.year).exists():
        ds.insert(0, {"loai": "phuong_phap", "nam": hom_nay.year, "tre": 0})
    return ds
