from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

ma_so_thue_validator = RegexValidator(
    r"^\d{10}(\d{2})?$", "Mã số thuế gồm 10 hoặc 12 chữ số (hộ kinh doanh dùng số định danh cá nhân)."
)


class NhomNganh(models.Model):
    """Danh mục nhóm ngành nghề theo Bảng A.2.

    Tỷ lệ % GTGT và thuế suất TNCN KHÔNG lưu ở đây mà lấy từ bảng tham số theo
    mã TY_LE_GTGT_<ma> và THUE_SUAT_TNCN_<ma> (NFR02).
    """

    class Ma(models.TextChoices):
        PHAN_PHOI = "PHAN_PHOI", "Phân phối, cung cấp hàng hóa"
        DICH_VU = "DICH_VU", "Dịch vụ, xây dựng không bao thầu nguyên vật liệu"
        SAN_XUAT = "SAN_XUAT", "Sản xuất, vận tải, dịch vụ gắn với hàng hóa, xây dựng có bao thầu NVL"
        NOI_DUNG_SO = "NOI_DUNG_SO", "Cung cấp sản phẩm, dịch vụ nội dung thông tin số"
        KHAC = "KHAC", "Hoạt động kinh doanh khác"

    ma = models.CharField("mã", max_length=20, choices=Ma.choices, unique=True)
    ten = models.CharField("tên nhóm ngành", max_length=255)
    thu_tu = models.PositiveSmallIntegerField("thứ tự", default=0)

    class Meta:
        verbose_name = "nhóm ngành nghề"
        verbose_name_plural = "nhóm ngành nghề"
        ordering = ["thu_tu"]

    def __str__(self):
        return self.ten

    @property
    def ma_tham_so_gtgt(self):
        return f"TY_LE_GTGT_{self.ma}"

    @property
    def ma_tham_so_tncn(self):
        return f"THUE_SUAT_TNCN_{self.ma}"


class HoKinhDoanh(models.Model):
    """Hồ sơ hộ kinh doanh (UC04, FR04)."""

    class TrangThai(models.TextChoices):
        HOAT_DONG = "HOAT_DONG", "Đang hoạt động"
        TAM_NGUNG = "TAM_NGUNG", "Tạm ngừng"
        CHAM_DUT = "CHAM_DUT", "Chấm dứt hoạt động"

    ten = models.CharField("tên hộ kinh doanh", max_length=255)
    ma_so_thue = models.CharField(
        "mã số thuế", max_length=12, unique=True, validators=[ma_so_thue_validator]
    )
    ho_ten_chu_ho = models.CharField("họ tên chủ hộ", max_length=255)
    dia_chi_tru_so = models.CharField("địa chỉ trụ sở", max_length=500)
    dien_thoai = models.CharField("điện thoại", max_length=15, blank=True)
    email = models.EmailField("email", blank=True)
    ngay_bat_dau_kinh_doanh = models.DateField("ngày bắt đầu kinh doanh", null=True, blank=True)
    trang_thai = models.CharField(
        "trạng thái", max_length=20, choices=TrangThai.choices, default=TrangThai.HOAT_DONG
    )
    ngay_dang_ky_hddt = models.DateField(
        "ngày đăng ký hóa đơn điện tử", null=True, blank=True,
        help_text="Để trống nếu chưa đăng ký; hệ thống sẽ nhắc hạn khi doanh thu vượt ngưỡng (R23).",
    )
    ngay_tao = models.DateTimeField("ngày tạo", auto_now_add=True)

    class Meta:
        verbose_name = "hộ kinh doanh"
        verbose_name_plural = "hộ kinh doanh"

    def __str__(self):
        return f"{self.ten} ({self.ma_so_thue})"


class NganhNgheHo(models.Model):
    """Ngành nghề kinh doanh cụ thể của hộ, gắn với một nhóm tỷ lệ (R09, R10, R12)."""

    ho = models.ForeignKey(
        HoKinhDoanh, on_delete=models.CASCADE, related_name="nganh_nghe", verbose_name="hộ kinh doanh"
    )
    nhom_nganh = models.ForeignKey(NhomNganh, on_delete=models.PROTECT, verbose_name="nhóm ngành")
    ten_nganh = models.CharField("tên ngành nghề", max_length=255, help_text="Ví dụ: Bán lẻ tạp hóa")
    ma_nganh_vsic = models.CharField("mã ngành (VSIC)", max_length=10, blank=True)
    thuoc_dien_giam_gtgt = models.BooleanField(
        "thuộc diện giảm 20% tỷ lệ GTGT",
        default=False,
        help_text="Hàng hóa, dịch vụ chịu thuế suất 10% không thuộc danh mục loại trừ (R10).",
    )
    dang_hoat_dong = models.BooleanField("đang hoạt động", default=True)

    class Meta:
        verbose_name = "ngành nghề của hộ"
        verbose_name_plural = "ngành nghề của hộ"
        constraints = [
            models.UniqueConstraint(fields=["ho", "ten_nganh"], name="nganh_khong_trung_ten_trong_ho")
        ]

    def __str__(self):
        return f"{self.ten_nganh} – {self.nhom_nganh.get_ma_display()}"


class DiaDiem(models.Model):
    """Địa điểm kinh doanh (R20, R22)."""

    class TrangThai(models.TextChoices):
        HOAT_DONG = "HOAT_DONG", "Đang hoạt động"
        TAM_NGUNG = "TAM_NGUNG", "Tạm ngừng"
        CHAM_DUT = "CHAM_DUT", "Chấm dứt"

    ho = models.ForeignKey(
        HoKinhDoanh, on_delete=models.CASCADE, related_name="dia_diem", verbose_name="hộ kinh doanh"
    )
    ten = models.CharField("tên địa điểm", max_length=255)
    dia_chi = models.CharField("địa chỉ", max_length=500)
    ma_dia_diem = models.CharField(
        "mã địa điểm", max_length=20, blank=True, help_text="Mã địa điểm ghi trên hóa đơn (R23)."
    )
    la_tru_so = models.BooleanField("là trụ sở chính", default=False)
    trang_thai = models.CharField(
        "trạng thái", max_length=20, choices=TrangThai.choices, default=TrangThai.HOAT_DONG
    )
    tam_ngung_tu = models.DateField("tạm ngừng từ ngày", null=True, blank=True)
    tam_ngung_den = models.DateField("tạm ngừng đến ngày", null=True, blank=True)

    class Meta:
        verbose_name = "địa điểm kinh doanh"
        verbose_name_plural = "địa điểm kinh doanh"

    def __str__(self):
        return self.ten

    def hoat_dong_ngay(self, ngay):
        """Địa điểm có hoạt động vào `ngay` không (UC08 bước 4, R22)."""
        if self.trang_thai == self.TrangThai.CHAM_DUT:
            return False
        if self.trang_thai == self.TrangThai.TAM_NGUNG:
            tu, den = self.tam_ngung_tu, self.tam_ngung_den
            return bool((tu and ngay < tu) or (den and ngay > den))
        return True

    def tam_ngung_tron(self, dau, cuoi):
        """Tạm ngừng (hoặc đã chấm dứt) trọn khoảng [dau, cuoi]: không phải khai quý đó (R22)."""
        if self.trang_thai == self.TrangThai.CHAM_DUT:
            return True
        if self.trang_thai != self.TrangThai.TAM_NGUNG:
            return False
        tu, den = self.tam_ngung_tu, self.tam_ngung_den
        return (tu is None or tu <= dau) and (den is None or den >= cuoi)

    def clean(self):
        if self.trang_thai == self.TrangThai.TAM_NGUNG and not self.tam_ngung_tu:
            raise ValidationError({"tam_ngung_tu": "Phải nhập ngày bắt đầu tạm ngừng."})
        if self.tam_ngung_tu and self.tam_ngung_den and self.tam_ngung_den < self.tam_ngung_tu:
            raise ValidationError({"tam_ngung_den": "Ngày kết thúc tạm ngừng phải sau ngày bắt đầu."})


class PhuongPhapNam(models.Model):
    """Phương pháp tính thuế TNCN đăng ký cho từng năm (UC12, FR05; R04, R14)."""

    class PhuongPhap(models.TextChoices):
        TY_LE_DOANH_THU = "TY_LE_DOANH_THU", "Thuế suất × doanh thu tính thuế (phương pháp 1)"
        THU_NHAP_TINH_THUE = "THU_NHAP_TINH_THUE", "Thu nhập tính thuế × 15% (phương pháp 2)"

    ho = models.ForeignKey(
        HoKinhDoanh, on_delete=models.CASCADE, related_name="phuong_phap_nam", verbose_name="hộ kinh doanh"
    )
    nam = models.PositiveSmallIntegerField(
        "năm tính thuế", validators=[MinValueValidator(2026), MaxValueValidator(2100)]
    )
    phuong_phap = models.CharField("phương pháp", max_length=30, choices=PhuongPhap.choices)
    tren_nguong_tu_dau_nam = models.BooleanField(
        "tự xác định doanh thu năm trên 01 tỷ đồng",
        default=True,
        help_text="Có: khai thuế từ quý 1. Không: chỉ khai từ quý có doanh thu lũy kế vượt 01 tỷ đồng (R03).",
    )
    nguoi_chon = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name="người chọn"
    )
    ngay_chon = models.DateTimeField("ngày chọn", auto_now_add=True)

    class Meta:
        verbose_name = "phương pháp tính thuế TNCN theo năm"
        verbose_name_plural = "phương pháp tính thuế TNCN theo năm"
        ordering = ["ho", "-nam"]
        constraints = [models.UniqueConstraint(fields=["ho", "nam"], name="mot_phuong_phap_moi_nam")]

    def __str__(self):
        return f"{self.ho.ten} – {self.nam}: {self.get_phuong_phap_display()}"
