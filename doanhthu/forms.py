from django import forms
from django.db.models import Q
from django.utils import timezone

from accounts.form_utils import BootstrapMixin, ONgay, TienField

from .models import GiaoDich


class GiaoDichForm(BootstrapMixin, forms.ModelForm):
    """UC08: ghi nhận doanh thu."""

    so_tien = TienField(label="Số tiền (đồng)", min_value=1)
    thue_gtgt_san_khau_tru = TienField(label="Thuế GTGT sàn đã khấu trừ", min_value=0, required=False)
    thue_tncn_san_khau_tru = TienField(label="Thuế TNCN sàn đã khấu trừ", min_value=0, required=False)
    xac_nhan_trung = forms.BooleanField(label="Tôi xác nhận số hóa đơn trùng là đúng", required=False)

    class Meta:
        model = GiaoDich
        fields = ("ngay_phat_sinh", "so_tien", "nganh", "dia_diem", "kenh_ban", "thue_gtgt_san_khau_tru",
                  "thue_tncn_san_khau_tru", "ky_hieu_hoa_don", "so_hoa_don", "dien_giai")
        widgets = {"ngay_phat_sinh": ONgay()}

    def __init__(self, *args, gioi_han=None, **kwargs):
        super().__init__(*args, **kwargs)
        gd = self.instance
        self.fields["nganh"].queryset = gd.ho.nganh_nghe.filter(Q(dang_hoat_dong=True) | Q(pk=gd.nganh_id)).select_related("nhom_nganh")
        dd = gd.ho.dia_diem.exclude(trang_thai="CHAM_DUT")
        if gioi_han is not None:
            dd = dd.filter(pk__in=gioi_han)
        self.fields["dia_diem"].queryset = dd
        self.fields["nganh"].empty_label = "Chọn ngành nghề"
        self.fields["dia_diem"].empty_label = "Chọn địa điểm"
        if not gd.pk:  # điền sẵn khi chỉ có một lựa chọn, để ghi một giao dịch không quá 3 bước (NFR06)
            self.dien_san("ngay_phat_sinh", timezone.localdate())
            for ten in ("nganh", "dia_diem"):
                ds = list(self.fields[ten].queryset[:2])
                if len(ds) == 1:
                    self.dien_san(ten, ds[0].pk)
        self.canh_bao_trung = False
        if not self.data.get("xac_nhan_trung"):
            self.fields["xac_nhan_trung"].widget = forms.HiddenInput()

    def clean_ngay_phat_sinh(self):
        ngay = self.cleaned_data["ngay_phat_sinh"]
        if ngay > timezone.localdate():
            raise forms.ValidationError("Ngày phát sinh không được ở tương lai.")
        if ngay.year < 2026:
            raise forms.ValidationError("Hệ thống áp dụng từ kỳ tính thuế năm 2026.")
        return ngay

    def clean_so_hoa_don(self):
        so = (self.cleaned_data.get("so_hoa_don") or "").strip()
        if so and not (so.isdigit() and len(so) <= 8):
            raise forms.ValidationError("Số hóa đơn gồm tối đa 8 chữ số.")
        return so

    def clean(self):
        dl = super().clean()
        for t in ("thue_gtgt_san_khau_tru", "thue_tncn_san_khau_tru"):
            dl[t] = dl.get(t) or 0
        if dl.get("so_tien") and dl["thue_gtgt_san_khau_tru"] + dl["thue_tncn_san_khau_tru"] > dl["so_tien"]:
            self.add_error("thue_gtgt_san_khau_tru", "Tổng thuế sàn khấu trừ không được lớn hơn số tiền.")
        if dl.get("so_hoa_don") and not dl.get("xac_nhan_trung"):
            trung = self.instance.ho.giao_dich.filter(
                da_huy=False, so_hoa_don=dl["so_hoa_don"], ky_hieu_hoa_don=dl.get("ky_hieu_hoa_don") or ""
            ).exclude(pk=self.instance.pk)
            if trung.exists():
                self.canh_bao_trung = True
                self.fields["xac_nhan_trung"].widget = forms.CheckboxInput(attrs={"class": "form-check-input"})
                self.add_error("so_hoa_don", "Số hóa đơn trùng với giao dịch khác. Sửa lại hoặc đánh dấu xác nhận bên dưới.")
        return dl
