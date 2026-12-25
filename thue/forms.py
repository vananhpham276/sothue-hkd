from django import forms
from django.utils import timezone

from accounts.form_utils import BootstrapMixin, ONgay, TienField

from .models import NopThue


class NopThueForm(BootstrapMixin, forms.ModelForm):
    """UC10."""

    so_tien = TienField(label="Số tiền (đồng)", min_value=1)

    class Meta:
        model = NopThue
        fields = ("ky", "sac_thue", "dia_diem", "so_tien", "ngay_nop", "so_chung_tu", "ghi_chu")
        widgets = {"ngay_nop": ONgay()}

    def __init__(self, *args, gioi_han=None, **kwargs):
        super().__init__(*args, **kwargs)
        ho = self.instance.ho
        self.fields["ky"].queryset = ho.ky_thue.exclude(trang_thai="CHUA_TINH")
        self.fields["ky"].label_from_instance = lambda k: f"Quý {k.quy}/{k.nam} ({k.get_trang_thai_display()})"
        dd = ho.dia_diem.all()
        if gioi_han is not None:
            dd = dd.filter(pk__in=gioi_han)
        # Nhiều địa điểm: nộp theo từng địa điểm (R20) nên bắt buộc chọn.
        self.fields["dia_diem"].queryset = dd
        self.fields["dia_diem"].required = gioi_han is not None or ho.dia_diem.count() > 1
        self.fields["ky"].empty_label = "Chọn kỳ thuế"
        self.fields["dia_diem"].empty_label = "Chọn địa điểm"
        self.fields["sac_thue"].choices = [("", "Chọn sắc thuế"), *NopThue._meta.get_field("sac_thue").choices]
        self.dien_san("ngay_nop", timezone.localdate())
        if dd.count() == 1:
            self.dien_san("dia_diem", dd.first().pk)

    def clean_ngay_nop(self):
        ngay = self.cleaned_data["ngay_nop"]
        if ngay > timezone.localdate():
            raise forms.ValidationError("Ngày nộp không được ở tương lai.")
        return ngay
