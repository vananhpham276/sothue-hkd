"""Tiện ích biểu mẫu dùng chung: lớp Bootstrap, ô ngày, ô tiền."""
import re

from django import forms


class ONgay(forms.DateInput):
    input_type = "date"

    def __init__(self, **kw):
        super().__init__(format="%Y-%m-%d", **kw)


class TienField(forms.DecimalField):
    """Ô tiền nhận cả "1500000" lẫn "1.500.000"; đơn vị đồng, không có phần lẻ."""

    def __init__(self, **kw):
        kw.setdefault("max_digits", 18)
        kw.setdefault("decimal_places", 0)
        kw["widget"] = forms.TextInput(attrs={"inputmode": "numeric", "data-tien": "1", "autocomplete": "off"})
        super().__init__(**kw)

    def to_python(self, value):
        if isinstance(value, str):
            value = value.strip()
            # Chỉ bỏ dấu phân cách hàng nghìn đúng nhóm 3 chữ số, để "1.5" không bị hiểu thành 15.
            if re.fullmatch(r"\d{1,3}([.,\s]\d{3})+", value):
                value = re.sub(r"\D", "", value)
        return super().to_python(value)

    def prepare_value(self, value):
        return value if value is None or isinstance(value, str) else f"{value:.0f}"


class BootstrapMixin:
    def dien_san(self, ten, gia_tri):
        """Điền sẵn ô còn trống. ModelForm luôn đặt khóa trong initial (giá trị None) nên không dùng được setdefault."""
        if self.initial.get(ten) in (None, ""):
            self.initial[ten] = gia_tri

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            w = f.widget
            if isinstance(w, (forms.CheckboxSelectMultiple, forms.RadioSelect)):
                continue  # Django gắn lớp vào cả khung bao ngoài nên định dạng bằng CSS trong app.css
            if isinstance(w, forms.CheckboxInput):
                w.attrs.setdefault("class", "form-check-input")
            elif isinstance(w, forms.Select):
                w.attrs.setdefault("class", "form-select")
            else:
                w.attrs.setdefault("class", "form-control")

    def full_clean(self):
        # Không đọc self.errors trong __init__: form con còn phải giới hạn queryset theo hộ trước khi kiểm tra.
        super().full_clean()
        for ten in self._errors or ():
            if ten in self.fields:
                w = self.fields[ten].widget
                w.attrs["class"] = f"{w.attrs.get('class', '')} is-invalid"
