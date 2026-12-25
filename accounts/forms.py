from django import forms
from django.contrib.auth.forms import UserCreationForm

from .form_utils import BootstrapMixin
from .models import NguoiDung


class TaiKhoanForm(BootstrapMixin, UserCreationForm):
    class Meta:
        model = NguoiDung
        fields = ("username", "last_name", "first_name", "so_dien_thoai")
        labels = {"last_name": "Họ và tên đệm", "first_name": "Tên"}

    def _tao(self, vai_tro, ho=None):
        self.instance.vai_tro = vai_tro
        self.instance.ho_kinh_doanh = ho


class ChuHoForm(TaiKhoanForm):
    """UC03: quản trị viên cấp tài khoản chủ hộ."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._tao(NguoiDung.VaiTro.CHU_HO)


class NguoiGhiSoForm(TaiKhoanForm):
    """UC05: chủ hộ cấp tài khoản người ghi sổ, có thể giới hạn địa điểm."""

    class Meta(TaiKhoanForm.Meta):
        fields = TaiKhoanForm.Meta.fields + ("dia_diem_duoc_phep",)
        widgets = {"dia_diem_duoc_phep": forms.CheckboxSelectMultiple}

    def __init__(self, *args, ho, **kwargs):
        super().__init__(*args, **kwargs)
        self._tao(NguoiDung.VaiTro.NGUOI_GHI_SO, ho)
        self.fields["dia_diem_duoc_phep"].queryset = ho.dia_diem.all()


class GioiHanForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = NguoiDung
        fields = ("last_name", "first_name", "so_dien_thoai", "dia_diem_duoc_phep")
        labels = {"last_name": "Họ và tên đệm", "first_name": "Tên"}
        widgets = {"dia_diem_duoc_phep": forms.CheckboxSelectMultiple}

    def __init__(self, *args, ho, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["dia_diem_duoc_phep"].queryset = ho.dia_diem.all()
