from datetime import timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.db.models import Q


class ThamSo(models.Model):
    """Tham số thuế dùng chung (Bảng A.5). Giá trị nằm ở các phiên bản có thời gian hiệu lực."""

    class Kieu(models.TextChoices):
        TIEN = "TIEN", "Số tiền (đồng)"
        TY_LE = "TY_LE", "Tỷ lệ (dạng thập phân: 0,01 = 1%)"
        HE_SO = "HE_SO", "Hệ số"
        SO_NGAY = "SO_NGAY", "Số ngày"
        SO_THANG = "SO_THANG", "Số tháng"
        SO_NAM = "SO_NAM", "Số năm"

    ma = models.CharField(
        "mã tham số",
        max_length=60,
        unique=True,
        validators=[RegexValidator(r"^[A-Z0-9_]+$", "Chỉ dùng chữ in hoa, số và dấu gạch dưới.")],
    )
    ten = models.CharField("tên tham số", max_length=255)
    kieu = models.CharField("kiểu giá trị", max_length=10, choices=Kieu.choices)
    mo_ta = models.TextField("mô tả", blank=True)
    la_tham_so_phap_ly = models.BooleanField(
        "là tham số pháp lý", default=True, help_text="Bỏ chọn với tham số vận hành (ví dụ số ngày nhắc trước hạn)."
    )

    class Meta:
        verbose_name = "tham số thuế"
        verbose_name_plural = "tham số thuế"
        ordering = ["ma"]

    def __str__(self):
        return self.ma


class PhienBanThamSo(models.Model):
    """Một giá trị của tham số trong một khoảng thời gian hiệu lực (UC02).

    Quy tắc:
    - Các phiên bản của cùng một tham số không được chồng lấn thời gian hiệu lực (UC02-4a).
    - Căn cứ pháp lý là bắt buộc (UC02-4b).
    - Khi thêm phiên bản mới bắt đầu sau một phiên bản đang mở (chưa có ngày kết thúc),
      phiên bản đang mở được tự động đặt ngày kết thúc = ngày bắt đầu mới − 1 (UC02-5).
    - Kết quả tính thuế của kỳ đã chốt lưu bản chụp tham số, nên không bị ảnh hưởng (NFR02).
    """

    tham_so = models.ForeignKey(
        ThamSo, on_delete=models.PROTECT, related_name="phien_ban", verbose_name="tham số"
    )
    gia_tri = models.DecimalField("giá trị", max_digits=20, decimal_places=6)
    hieu_luc_tu = models.DateField("hiệu lực từ")
    hieu_luc_den = models.DateField("hiệu lực đến", null=True, blank=True, help_text="Để trống nếu chưa xác định.")
    can_cu = models.TextField("căn cứ pháp lý", help_text="Số hiệu văn bản, điểm, khoản, Điều.")
    da_dong_phien_ban_truoc = models.BooleanField(
        default=False, editable=False,
        help_text="Khi lưu đã tự đặt ngày kết thúc cho phiên bản trước; dùng để khôi phục khi thu hồi.",
    )
    nguoi_tao = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="người tạo"
    )
    ngay_tao = models.DateTimeField("ngày tạo", auto_now_add=True)

    class Meta:
        verbose_name = "phiên bản tham số"
        verbose_name_plural = "phiên bản tham số"
        ordering = ["tham_so__ma", "-hieu_luc_tu"]
        constraints = [
            models.UniqueConstraint(fields=["tham_so", "hieu_luc_tu"], name="phien_ban_khong_trung_ngay_bat_dau")
        ]

    def __str__(self):
        den = self.hieu_luc_den.strftime("%d/%m/%Y") if self.hieu_luc_den else "(mở)"
        return f"{self.tham_so.ma} = {self.gia_tri} [{self.hieu_luc_tu:%d/%m/%Y} – {den}]"

    def _phien_ban_mo_truoc_do(self):
        """Phiên bản đang mở bắt đầu trước phiên bản này: sẽ được tự đóng khi lưu."""
        return (
            PhienBanThamSo.objects.filter(
                tham_so_id=self.tham_so_id, hieu_luc_den__isnull=True, hieu_luc_tu__lt=self.hieu_luc_tu
            )
            .exclude(pk=self.pk)
            .first()
        )

    def clean(self):
        if not (self.can_cu or "").strip():
            raise ValidationError({"can_cu": "Phải nhập căn cứ pháp lý."})
        if self.hieu_luc_den and self.hieu_luc_den < self.hieu_luc_tu:
            raise ValidationError({"hieu_luc_den": "Ngày kết thúc hiệu lực phải sau ngày bắt đầu."})
        if not self.tham_so_id or not self.hieu_luc_tu:
            return
        se_tu_dong = self._phien_ban_mo_truoc_do()
        chong_lan = PhienBanThamSo.objects.filter(tham_so_id=self.tham_so_id).exclude(pk=self.pk)
        chong_lan = chong_lan.filter(Q(hieu_luc_den__isnull=True) | Q(hieu_luc_den__gte=self.hieu_luc_tu))
        if self.hieu_luc_den:
            chong_lan = chong_lan.filter(hieu_luc_tu__lte=self.hieu_luc_den)
        if se_tu_dong:
            chong_lan = chong_lan.exclude(pk=se_tu_dong.pk)
        xung_dot = chong_lan.first()
        if xung_dot:
            raise ValidationError(f"Thời gian hiệu lực chồng lấn với phiên bản: {xung_dot}")

    def save(self, *args, **kwargs):
        with transaction.atomic():
            truoc = self._phien_ban_mo_truoc_do()
            if truoc:
                truoc.hieu_luc_den = self.hieu_luc_tu - timedelta(days=1)
                truoc.save(update_fields=["hieu_luc_den"])
                self.da_dong_phien_ban_truoc = True
            super().save(*args, **kwargs)


class NgayNghi(models.Model):
    """Ngày nghỉ lễ, dùng để lùi hạn nộp sang ngày làm việc tiếp theo (R16).

    Thứ Bảy, Chủ nhật được xử lý tự động; bảng này chỉ cần các ngày lễ, Tết.
    """

    ngay = models.DateField("ngày", unique=True)
    ten = models.CharField("tên ngày nghỉ", max_length=255)

    class Meta:
        verbose_name = "ngày nghỉ lễ"
        verbose_name_plural = "ngày nghỉ lễ"
        ordering = ["ngay"]

    def __str__(self):
        return f"{self.ngay:%d/%m/%Y} – {self.ten}"
