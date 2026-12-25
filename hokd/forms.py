from django import forms

from accounts.form_utils import BootstrapMixin, ONgay
from thue.models import KyThue

from .models import DiaDiem, HoKinhDoanh, NganhNgheHo


class HoForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = HoKinhDoanh
        exclude = ("ngay_tao",)
        widgets = {"ngay_bat_dau_kinh_doanh": ONgay(), "ngay_dang_ky_hddt": ONgay()}


class NganhForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = NganhNgheHo
        exclude = ("ho",)

    def clean(self):
        dl = super().clean()
        # Đổi nhóm tỷ lệ của ngành đã có giao dịch trong kỳ đã chốt sẽ làm sổ lệch với số đã khai.
        if self.instance.pk and {"nhom_nganh", "thuoc_dien_giam_gtgt"} & set(self.changed_data):
            ngay = self.instance.giaodich_set.filter(da_huy=False).values_list("ngay_phat_sinh", flat=True)
            chot = set(KyThue.objects.filter(ho=self.instance.ho, trang_thai=KyThue.TrangThai.DA_CHOT).values_list("nam", "quy"))
            if any((n.year, (n.month - 1) // 3 + 1) in chot for n in ngay):
                raise forms.ValidationError(
                    "Ngành nghề đã có giao dịch trong kỳ đã chốt nên không đổi được nhóm tỷ lệ. Hãy thêm ngành nghề mới."
                )
        return dl


class DiaDiemForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = DiaDiem
        exclude = ("ho",)
        widgets = {"tam_ngung_tu": ONgay(), "tam_ngung_den": ONgay()}


class PhuongPhapForm(BootstrapMixin, forms.Form):
    phuong_phap = forms.ChoiceField(label="Phương pháp tính thuế TNCN", widget=forms.RadioSelect)
    tren_nguong_tu_dau_nam = forms.BooleanField(
        label="Tự xác định doanh thu cả năm trên 01 tỷ đồng", required=False,
        help_text="Chọn: khai thuế từ quý 1. Bỏ chọn: chỉ khai từ quý có doanh thu lũy kế vượt 01 tỷ đồng (R03).",
    )

    def __init__(self, *args, duoc_phep, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phuong_phap"].choices = [(p.value, p.label) for p in duoc_phep]
