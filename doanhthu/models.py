from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class GiaoDich(models.Model):
    """Giao dịch doanh thu (UC08, FR06; R06, R07, R08, R21).

    Không xóa cứng: hủy giao dịch bằng cờ `da_huy` kèm lý do (NFR04).
    """

    class KenhBan(models.TextChoices):
        TRUC_TIEP = "TRUC_TIEP", "Bán trực tiếp"
        TRUC_TUYEN = "TRUC_TUYEN", "Website, mạng xã hội (tự thu tiền)"
        SAN_TMDT = "SAN_TMDT", "Sàn TMĐT có chức năng thanh toán (sàn khấu trừ thuế)"

    ho = models.ForeignKey(
        "hokd.HoKinhDoanh", on_delete=models.PROTECT, related_name="giao_dich", verbose_name="hộ kinh doanh"
    )
    ngay_phat_sinh = models.DateField("ngày phát sinh", help_text="Thời điểm ghi nhận doanh thu (R07).")
    dia_diem = models.ForeignKey("hokd.DiaDiem", on_delete=models.PROTECT, verbose_name="địa điểm")
    nganh = models.ForeignKey("hokd.NganhNgheHo", on_delete=models.PROTECT, verbose_name="ngành nghề")
    kenh_ban = models.CharField("kênh bán", max_length=20, choices=KenhBan.choices, default=KenhBan.TRUC_TIEP)
    so_tien = models.DecimalField(
        "số tiền (đồng)", max_digits=18, decimal_places=0, validators=[MinValueValidator(1)]
    )
    ky_hieu_hoa_don = models.CharField("ký hiệu hóa đơn", max_length=20, blank=True)
    so_hoa_don = models.CharField("số hóa đơn tham chiếu", max_length=20, blank=True)
    dien_giai = models.CharField("diễn giải", max_length=500, blank=True)

    # Doanh thu qua sàn TMĐT đã được sàn khấu trừ, khai thay, nộp thay (R21, UC08-3a)
    thue_gtgt_san_khau_tru = models.DecimalField(
        "thuế GTGT sàn đã khấu trừ", max_digits=18, decimal_places=0, default=0, validators=[MinValueValidator(0)]
    )
    thue_tncn_san_khau_tru = models.DecimalField(
        "thuế TNCN sàn đã khấu trừ", max_digits=18, decimal_places=0, default=0, validators=[MinValueValidator(0)]
    )

    da_huy = models.BooleanField("đã hủy", default=False)
    ly_do_huy = models.CharField("lý do hủy", max_length=500, blank=True)

    nguoi_tao = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+", verbose_name="người tạo"
    )
    ngay_tao = models.DateTimeField("ngày tạo", auto_now_add=True)
    nguoi_sua = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name="người sửa",
    )
    ngay_sua = models.DateTimeField("ngày sửa", auto_now=True)

    class Meta:
        verbose_name = "giao dịch doanh thu"
        verbose_name_plural = "giao dịch doanh thu"
        ordering = ["-ngay_phat_sinh", "-id"]
        indexes = [
            models.Index(fields=["ho", "ngay_phat_sinh"]),
            models.Index(fields=["ho", "da_huy"]),
        ]

    def __str__(self):
        return f"{self.ngay_phat_sinh:%d/%m/%Y} – {self.so_tien:,.0f} đ"

    @property
    def nam(self):
        return self.ngay_phat_sinh.year

    @property
    def quy(self):
        return (self.ngay_phat_sinh.month - 1) // 3 + 1

    @property
    def la_san_khau_tru(self):
        return self.kenh_ban == self.KenhBan.SAN_TMDT

    def clean(self):
        loi = {}
        if self.ho_id and self.dia_diem_id and self.dia_diem.ho_id != self.ho_id:
            loi["dia_diem"] = "Địa điểm không thuộc hộ kinh doanh này."
        if self.ho_id and self.nganh_id and self.nganh.ho_id != self.ho_id:
            loi["nganh"] = "Ngành nghề không thuộc hộ kinh doanh này."
        if self.nganh_id and not self.nganh.dang_hoat_dong:
            loi["nganh"] = "Ngành nghề đã ngừng hoạt động."
        if self.dia_diem_id and self.ngay_phat_sinh and not self.dia_diem.hoat_dong_ngay(self.ngay_phat_sinh):
            loi["dia_diem"] = "Địa điểm đã chấm dứt hoặc đang tạm ngừng vào ngày phát sinh."
        if not self.la_san_khau_tru and (self.thue_gtgt_san_khau_tru or self.thue_tncn_san_khau_tru):
            loi["kenh_ban"] = "Chỉ giao dịch qua sàn TMĐT mới có thuế sàn đã khấu trừ."
        if self.da_huy and not self.ly_do_huy.strip():
            loi["ly_do_huy"] = "Phải nhập lý do khi hủy giao dịch."
        if self.ho_id and self.ngay_phat_sinh and self.ky_da_chot():
            loi["ngay_phat_sinh"] = (
                f"Quý {self.quy}/{self.nam} đã chốt (hoặc quý sau đã chốt). Chủ hộ cần mở lại kỳ trước khi thay đổi."
            )
        if loi:
            raise ValidationError(loi)

    def ky_da_chot(self):
        """Quý bị khóa khi đã chốt, hoặc khi một quý sau trong năm đã chốt mà quý này không được mở lại.

        Vế sau cần thiết vì mức trừ 01 tỷ và doanh thu lũy kế của quý sau phụ thuộc quý trước.
        """
        from thue.models import KyThue

        ky = dict(
            KyThue.objects.filter(ho_id=self.ho_id, nam=self.nam, quy__gte=self.quy).values_list("quy", "trang_thai")
        )
        if self.quy in ky and ky[self.quy] in (KyThue.TrangThai.DA_CHOT, KyThue.TrangThai.MO_LAI):
            return ky[self.quy] == KyThue.TrangThai.DA_CHOT
        return KyThue.TrangThai.DA_CHOT in ky.values()
