from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

TIEN = {"max_digits": 18, "decimal_places": 0, "default": 0}
TY_LE = {"max_digits": 10, "decimal_places": 6, "default": 0}


class KyThue(models.Model):
    """Kỳ khai thuế quý của một hộ (UC13, UC14; FR08, FR10)."""

    class TrangThai(models.TextChoices):
        CHUA_TINH = "CHUA_TINH", "Chưa tính"
        TAM_TINH = "TAM_TINH", "Tạm tính"
        DA_CHOT = "DA_CHOT", "Đã chốt"
        MO_LAI = "MO_LAI", "Mở lại để khai bổ sung"

    ho = models.ForeignKey(
        "hokd.HoKinhDoanh", on_delete=models.PROTECT, related_name="ky_thue", verbose_name="hộ kinh doanh"
    )
    nam = models.PositiveSmallIntegerField("năm")
    quy = models.PositiveSmallIntegerField("quý", validators=[MinValueValidator(1), MaxValueValidator(4)])
    trang_thai = models.CharField(
        "trạng thái", max_length=20, choices=TrangThai.choices, default=TrangThai.CHUA_TINH
    )
    han_nop = models.DateField("hạn nộp hồ sơ và tiền thuế", null=True, blank=True)
    dau_van_tay_du_lieu = models.CharField(
        "dấu vân tay dữ liệu", max_length=64, blank=True,
        help_text="Băm các giao dịch tại lần tính gần nhất; dùng để phát hiện dữ liệu thay đổi trước khi chốt (UC14-4a).",
    )
    ngay_chot = models.DateTimeField("ngày chốt", null=True, blank=True)
    nguoi_chot = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name="người chốt",
    )

    class Meta:
        verbose_name = "kỳ thuế"
        verbose_name_plural = "kỳ thuế"
        ordering = ["ho", "-nam", "-quy"]
        constraints = [models.UniqueConstraint(fields=["ho", "nam", "quy"], name="ky_thue_duy_nhat")]

    def __str__(self):
        return f"Quý {self.quy}/{self.nam} – {self.ho.ten}"


class KetQuaThue(models.Model):
    """Một lần tính thuế của kỳ. Mỗi lần chốt lại giữ bản cũ ở trạng thái LICH_SU (UC14-1a)."""

    class TrangThai(models.TextChoices):
        TAM_TINH = "TAM_TINH", "Tạm tính"
        DA_CHOT = "DA_CHOT", "Đã chốt"
        LICH_SU = "LICH_SU", "Lịch sử (bản chốt trước)"

    ky = models.ForeignKey(KyThue, on_delete=models.CASCADE, related_name="ket_qua", verbose_name="kỳ thuế")
    phien_ban = models.PositiveSmallIntegerField("lần tính", default=1)
    trang_thai = models.CharField("trạng thái", max_length=20, choices=TrangThai.choices)

    co_nghia_vu = models.BooleanField("phát sinh nghĩa vụ khai thuế", default=True)
    tinh_tu_ngay = models.DateField(
        "tính trên doanh thu từ ngày", null=True, blank=True,
        help_text="Ngày đầu quý; hoặc 01/01 nếu đây là quý đầu tiên doanh thu lũy kế vượt ngưỡng (UC13-2b).",
    )
    vuot_nhom_2 = models.BooleanField("lũy kế vượt 03 tỷ", default=False)
    tong_doanh_thu = models.DecimalField("tổng doanh thu quý", **TIEN)
    doanh_thu_san_khau_tru = models.DecimalField("doanh thu sàn đã khấu trừ", **TIEN)
    doanh_thu_luy_ke_nam = models.DecimalField("doanh thu lũy kế từ đầu năm", **TIEN)
    muc_tru_da_dung_trong_ky = models.DecimalField("mức trừ dùng trong kỳ", **TIEN)
    muc_tru_con_lai = models.DecimalField("mức trừ còn lại sau kỳ", **TIEN)
    thue_gtgt = models.DecimalField("thuế GTGT phải nộp", **TIEN)
    thue_tncn = models.DecimalField("thuế TNCN phải nộp", **TIEN)
    thue_gtgt_san_khau_tru = models.DecimalField("thuế GTGT sàn đã khấu trừ", **TIEN)
    thue_tncn_san_khau_tru = models.DecimalField("thuế TNCN sàn đã khấu trừ", **TIEN)

    tncn_nop_thua = models.DecimalField("thuế TNCN sàn khấu trừ vượt số phát sinh", **TIEN)

    tham_so_ap_dung = models.JSONField(
        "tham số đã áp dụng", default=dict, encoder=DjangoJSONEncoder,
        help_text="Bản chụp mã, giá trị, hiệu lực, căn cứ của mọi tham số dùng khi tính (NFR02).",
    )
    ly_do = models.CharField("lý do (khi mở lại)", max_length=500, blank=True)
    nguoi_tao = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+", verbose_name="người tính"
    )
    ngay_tao = models.DateTimeField("thời điểm tính", auto_now_add=True)

    class Meta:
        verbose_name = "kết quả tính thuế"
        verbose_name_plural = "kết quả tính thuế"
        ordering = ["ky", "-phien_ban"]

    def __str__(self):
        return f"{self.ky} – lần {self.phien_ban} ({self.get_trang_thai_display()})"

    @property
    def tong_thue(self):
        return self.thue_gtgt + self.thue_tncn


class ChiTietKetQua(models.Model):
    """Kết quả theo từng địa điểm × ngành nghề (R09, R12, R20)."""

    ket_qua = models.ForeignKey(KetQuaThue, on_delete=models.CASCADE, related_name="chi_tiet")
    dia_diem = models.ForeignKey("hokd.DiaDiem", on_delete=models.PROTECT, verbose_name="địa điểm")
    nganh = models.ForeignKey("hokd.NganhNgheHo", on_delete=models.PROTECT, verbose_name="ngành nghề")

    doanh_thu = models.DecimalField("doanh thu", **TIEN)
    doanh_thu_tu_khai = models.DecimalField("doanh thu tự khai (không gồm sàn)", **TIEN)
    ty_le_gtgt = models.DecimalField("tỷ lệ GTGT", **TY_LE)
    he_so_giam = models.DecimalField("hệ số giảm", max_digits=10, decimal_places=6, default=1)
    thue_gtgt = models.DecimalField("thuế GTGT", **TIEN)
    muc_tru_phan_bo = models.DecimalField("mức trừ phân bổ", **TIEN)
    doanh_thu_tinh_tncn = models.DecimalField("doanh thu tính thuế TNCN", **TIEN)
    thue_suat_tncn = models.DecimalField("thuế suất TNCN", **TY_LE)
    tncn_phat_sinh = models.DecimalField("thuế TNCN phát sinh", **TIEN)
    tncn_san_khau_tru = models.DecimalField("thuế TNCN sàn đã khấu trừ", **TIEN)
    thue_tncn = models.DecimalField("thuế TNCN tự nộp", **TIEN)

    class Meta:
        verbose_name = "chi tiết kết quả"
        verbose_name_plural = "chi tiết kết quả"


class NopThue(models.Model):
    """Ghi nhận việc nộp thuế (UC10, FR12)."""

    class SacThue(models.TextChoices):
        GTGT = "GTGT", "Thuế GTGT"
        TNCN = "TNCN", "Thuế TNCN"

    ho = models.ForeignKey(
        "hokd.HoKinhDoanh", on_delete=models.PROTECT, related_name="nop_thue", verbose_name="hộ kinh doanh"
    )
    ky = models.ForeignKey(KyThue, on_delete=models.PROTECT, related_name="nop_thue", verbose_name="kỳ thuế")
    sac_thue = models.CharField("sắc thuế", max_length=10, choices=SacThue.choices)
    dia_diem = models.ForeignKey(
        "hokd.DiaDiem", on_delete=models.PROTECT, null=True, blank=True, verbose_name="địa điểm",
        help_text="Phương pháp 1, nhiều địa điểm: nộp theo từng địa điểm (R20).",
    )
    so_tien = models.DecimalField("số tiền (đồng)", max_digits=18, decimal_places=0, validators=[MinValueValidator(1)])
    ngay_nop = models.DateField("ngày nộp")
    so_chung_tu = models.CharField("số chứng từ", max_length=50, blank=True)
    ghi_chu = models.CharField("ghi chú", max_length=500, blank=True)
    da_huy = models.BooleanField("đã hủy", default=False)
    nguoi_tao = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+", verbose_name="người ghi"
    )
    ngay_tao = models.DateTimeField("ngày ghi", auto_now_add=True)

    class Meta:
        verbose_name = "lần nộp thuế"
        verbose_name_plural = "nộp thuế"
        ordering = ["-ngay_nop"]

    def __str__(self):
        return f"{self.get_sac_thue_display()} {self.ky} – {self.so_tien:,.0f} đ"
