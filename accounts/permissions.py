"""Phân quyền theo vai trò (FR01) và tách dữ liệu theo hộ (NFR03).

Quy ước cho mọi view nghiệp vụ:
- Kế thừa HoKinhDoanhMixin (hoặc ChuHoMixin) và luôn lọc truy vấn theo `self.ho`.
- Không bao giờ lấy mã hộ từ URL hay form.
- Người ghi sổ bị giới hạn địa điểm: lọc thêm theo `self.gioi_han` (UC05).
"""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect

from .models import NguoiDung

VT = NguoiDung.VaiTro


class VaiTroMixin(LoginRequiredMixin):
    vai_tro_cho_phep: tuple = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if self.vai_tro_cho_phep and request.user.vai_tro not in self.vai_tro_cho_phep:
            raise PermissionDenied("Vai trò của bạn không được dùng chức năng này.")
        return super().dispatch(request, *args, **kwargs)


class HoKinhDoanhMixin(VaiTroMixin):
    """Chức năng của Người ghi sổ; Chủ hộ dùng được nhờ quan hệ kế thừa (Bảng 2.2)."""

    vai_tro_cho_phep = (VT.NGUOI_GHI_SO, VT.CHU_HO)
    can_ho = True  # đặt False cho trang chủ hộ dùng trước khi có hồ sơ hộ

    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if user.is_authenticated and user.vai_tro in self.vai_tro_cho_phep:
            self.ho = user.ho_kinh_doanh
            self.gioi_han = user.dia_diem_gioi_han()
            if self.can_ho and self.ho is None:
                messages.info(request, "Hãy thiết lập hồ sơ hộ kinh doanh trước.")
                return redirect("ho-so")
        return super().dispatch(request, *args, **kwargs)

    def loc_dia_diem(self, qs, truong="dia_diem_id"):
        return qs if self.gioi_han is None else qs.filter(**{f"{truong}__in": self.gioi_han})


class ChuHoMixin(HoKinhDoanhMixin):
    """Chức năng ra quyết định chỉ dành cho Chủ hộ (UC04, UC05, UC07, UC12–UC15)."""

    vai_tro_cho_phep = (VT.CHU_HO,)


class QuanTriMixin(VaiTroMixin):
    vai_tro_cho_phep = (VT.QUAN_TRI,)
