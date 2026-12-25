"""Lịch kỳ thuế: ngày đầu/cuối quý, hạn nộp (R15, R16, R17), hạn đăng ký HĐĐT (R23)."""
import calendar
from datetime import date, timedelta

from thamso.models import NgayNghi
from thamso.services import lay_gia_tri


def quy_cua(ngay: date) -> int:
    return (ngay.month - 1) // 3 + 1


def dau_quy(nam: int, quy: int) -> date:
    return date(nam, 3 * quy - 2, 1)


def cuoi_quy(nam: int, quy: int) -> date:
    thang = 3 * quy
    return date(nam, thang, calendar.monthrange(nam, thang)[1])


def ngay_lam_viec_tiep_theo(ngay: date) -> date:
    """Lùi sang ngày làm việc kế tiếp nếu rơi vào thứ Bảy, Chủ nhật hoặc ngày nghỉ lễ."""
    nghi = set(NgayNghi.objects.filter(ngay__gte=ngay, ngay__lte=ngay + timedelta(days=30)).values_list("ngay", flat=True))
    while ngay.weekday() >= 5 or ngay in nghi:
        ngay += timedelta(days=1)
    return ngay


def han_nop_quy(nam: int, quy: int) -> date:
    cuoi = cuoi_quy(nam, quy)
    thang = cuoi.month + int(lay_gia_tri("HAN_NOP_QUY", cuoi))
    nam_han, thang = cuoi.year + (thang - 1) // 12, (thang - 1) % 12 + 1
    return ngay_lam_viec_tiep_theo(date(nam_han, thang, calendar.monthrange(nam_han, thang)[1]))


def han_dang_ky_hddt(nam: int, quy: int) -> date:
    """30 ngày kể từ ngày cuối của quý có doanh thu lũy kế vượt 01 tỷ đồng."""
    cuoi = cuoi_quy(nam, quy)
    return cuoi + timedelta(days=int(lay_gia_tri("THOI_HAN_DANG_KY_HDDT", cuoi)))
