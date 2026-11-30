"""Tra cứu tham số theo ngày hiệu lực. Mọi nơi tính thuế đều lấy tham số qua module này."""
from datetime import date
from decimal import Decimal

from django.db.models import Q

from .models import PhienBanThamSo


class ThieuThamSo(Exception):
    """Không có phiên bản tham số hiệu lực cho ngày cần tính (UC13-3a)."""

    def __init__(self, ma: str, ngay: date):
        self.ma = ma
        self.ngay = ngay
        super().__init__(f"Thiếu tham số {ma} có hiệu lực ngày {ngay:%d/%m/%Y}. Đề nghị quản trị viên bổ sung.")


_BAT_BUOC = object()


def lay_phien_ban(ma: str, ngay: date) -> PhienBanThamSo | None:
    return (
        PhienBanThamSo.objects.select_related("tham_so")
        .filter(tham_so__ma=ma, hieu_luc_tu__lte=ngay)
        .filter(Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=ngay))
        .order_by("-hieu_luc_tu")
        .first()
    )


def lay_gia_tri(ma: str, ngay: date, mac_dinh=_BAT_BUOC) -> Decimal:
    """Giá trị tham số `ma` có hiệu lực vào `ngay`.

    Truyền `mac_dinh` cho tham số không bắt buộc, ví dụ HE_SO_GIAM_GTGT hết hiệu lực
    sau 31/12/2026 thì dùng mac_dinh=Decimal("1").
    """
    pb = lay_phien_ban(ma, ngay)
    if pb is not None:
        return pb.gia_tri
    if mac_dinh is _BAT_BUOC:
        raise ThieuThamSo(ma, ngay)
    return mac_dinh
