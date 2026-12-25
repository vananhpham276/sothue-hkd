"""UC12: các phương pháp tính thuế TNCN được phép chọn cho một năm (Bảng 2.10; R02, R04, R14)."""
from datetime import date

from thamso.services import lay_gia_tri

from .models import PhuongPhapNam

PP = PhuongPhapNam.PhuongPhap


def phuong_phap_duoc_phep(ho, nam: int):
    """Trả về (danh sách mã phương pháp được phép, lời giải thích)."""
    from thue.services import doanh_thu_luy_ke

    pp = dict(PhuongPhapNam.objects.filter(ho=ho, nam__in=(nam - 1, nam - 2)).values_list("nam", "phuong_phap"))
    truoc = pp.get(nam - 1)
    if truoc is None:
        return [PP.TY_LE_DOANH_THU, PP.THU_NHAP_TINH_THUE], "Chưa có dữ liệu phương pháp của năm trước: được chọn một trong hai phương pháp."
    cuoi = date(nam - 1, 12, 31)
    if doanh_thu_luy_ke(ho, date(nam - 1, 1, 1), cuoi) > lay_gia_tri("NGUONG_TREN_NHOM_2", cuoi):
        return [PP.THU_NHAP_TINH_THUE], f"Doanh thu năm {nam - 1} vượt 03 tỷ đồng: bắt buộc dùng phương pháp thu nhập tính thuế (R04)."
    if truoc == PP.THU_NHAP_TINH_THUE and pp.get(nam - 2) != PP.THU_NHAP_TINH_THUE:
        return [PP.THU_NHAP_TINH_THUE], f"Năm {nam - 1} là năm đầu áp dụng phương pháp thu nhập tính thuế: phải ổn định 02 năm liên tục (R14)."
    return [PP.TY_LE_DOANH_THU, PP.THU_NHAP_TINH_THUE], "Được chọn một trong hai phương pháp."
