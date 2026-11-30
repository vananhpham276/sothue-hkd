from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.db import models


class NhatKy(models.Model):
    """Nhật ký thao tác (UC07, FR17, NFR04): ai, lúc nào, làm gì, giá trị cũ và mới."""

    class HanhDong(models.TextChoices):
        THEM = "THEM", "Thêm"
        SUA = "SUA", "Sửa"
        HUY = "HUY", "Hủy"
        TINH = "TINH", "Tính thuế"
        CHOT = "CHOT", "Chốt kỳ"
        MO_LAI = "MO_LAI", "Mở lại kỳ"
        DANG_NHAP = "DANG_NHAP", "Đăng nhập"
        CAP_NHAT_THAM_SO = "CAP_NHAT_THAM_SO", "Cập nhật tham số"

    ho = models.ForeignKey(
        "hokd.HoKinhDoanh", on_delete=models.CASCADE, null=True, blank=True, related_name="nhat_ky",
        verbose_name="hộ kinh doanh",
    )
    nguoi_dung = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name="người thực hiện"
    )
    thoi_diem = models.DateTimeField("thời điểm", auto_now_add=True, db_index=True)
    hanh_dong = models.CharField("hành động", max_length=20, choices=HanhDong.choices)
    doi_tuong = models.CharField("đối tượng", max_length=100, help_text="Ví dụ: doanhthu.GiaoDich")
    doi_tuong_id = models.CharField("mã đối tượng", max_length=50, blank=True)
    gia_tri_cu = models.JSONField("giá trị cũ", null=True, blank=True, encoder=DjangoJSONEncoder)
    gia_tri_moi = models.JSONField("giá trị mới", null=True, blank=True, encoder=DjangoJSONEncoder)
    ghi_chu = models.CharField("ghi chú", max_length=500, blank=True)

    class Meta:
        verbose_name = "nhật ký thao tác"
        verbose_name_plural = "nhật ký thao tác"
        ordering = ["-thoi_diem"]

    def __str__(self):
        return f"{self.thoi_diem:%d/%m/%Y %H:%M} {self.nguoi_dung} {self.get_hanh_dong_display()} {self.doi_tuong}"


class ThongBao(models.Model):
    """Cảnh báo và nhắc hạn gửi cho chủ hộ (UC09, UC17; FR07, FR14)."""

    class Loai(models.TextChoices):
        VUOT_1_TY = "VUOT_1_TY", "Doanh thu lũy kế vượt 01 tỷ"
        VUOT_3_TY = "VUOT_3_TY", "Doanh thu lũy kế vượt 03 tỷ"
        HAN_NOP = "HAN_NOP", "Nhắc hạn nộp tờ khai và tiền thuế"
        HAN_HDDT = "HAN_HDDT", "Nhắc hạn đăng ký hóa đơn điện tử"
        THAM_SO = "THAM_SO", "Tham số thuế thay đổi"

    ho = models.ForeignKey(
        "hokd.HoKinhDoanh", on_delete=models.CASCADE, related_name="thong_bao", verbose_name="hộ kinh doanh"
    )
    loai = models.CharField("loại", max_length=20, choices=Loai.choices)
    tieu_de = models.CharField("tiêu đề", max_length=255)
    noi_dung = models.TextField("nội dung")
    han = models.DateField("hạn liên quan", null=True, blank=True)
    khoa = models.CharField(
        "khóa chống trùng", max_length=100, help_text="Ví dụ HAN_NOP-2026-Q4: mỗi khóa chỉ tạo một thông báo."
    )
    da_doc = models.BooleanField("đã đọc", default=False)
    ngay_tao = models.DateTimeField("ngày tạo", auto_now_add=True)

    class Meta:
        verbose_name = "thông báo"
        verbose_name_plural = "thông báo"
        ordering = ["da_doc", "-ngay_tao"]
        constraints = [models.UniqueConstraint(fields=["ho", "khoa"], name="thong_bao_khong_trung")]

    def __str__(self):
        return self.tieu_de
