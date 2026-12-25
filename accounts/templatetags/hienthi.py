"""Bộ lọc hiển thị số tiền, tỷ lệ theo kiểu Việt Nam."""
from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def tien(so):
    """1234567 → 1.234.567"""
    if so is None or so == "":
        return "–"
    return f"{Decimal(so):,.0f}".replace(",", ".")


@register.filter
def gon(so):
    """1000000000 → 1 tỷ; dưới 1 tỷ thì ghi theo triệu."""
    so = Decimal(so)
    chia, don_vi = (10**9, "tỷ") if so >= 10**9 else (10**6, "triệu")
    return f"{so_gon(so / chia)} {don_vi}"


@register.filter
def phan_tram(so):
    """0.005 → 0,5%"""
    if so is None or so == "":
        return "–"
    return format((Decimal(so) * 100).normalize(), "f").replace(".", ",") + "%"


@register.filter
def so_gon(so):
    """0.800000 → 0,8"""
    return format(Decimal(so).normalize(), "f").replace(".", ",")
