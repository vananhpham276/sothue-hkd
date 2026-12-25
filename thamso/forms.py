from django import forms

from accounts.form_utils import BootstrapMixin, ONgay

from .models import PhienBanThamSo


class PhienBanForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = PhienBanThamSo
        fields = ("gia_tri", "hieu_luc_tu", "hieu_luc_den", "can_cu")
        widgets = {"hieu_luc_tu": ONgay(), "hieu_luc_den": ONgay(), "can_cu": forms.Textarea(attrs={"rows": 2})}

    def clean_gia_tri(self):
        v, kieu = self.cleaned_data["gia_tri"], self.instance.tham_so.kieu
        if v < 0:
            raise forms.ValidationError("Giá trị không được âm.")
        if kieu in ("TY_LE", "HE_SO") and v > 1:
            raise forms.ValidationError("Nhập dạng thập phân không lớn hơn 1 (ví dụ 0.01 = 1%).")
        if kieu in ("SO_NGAY", "SO_THANG", "SO_NAM", "TIEN") and v != v.to_integral_value():
            raise forms.ValidationError("Giá trị phải là số nguyên.")
        return v
