from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models


class NguoiDung(AbstractUser):
    """Tài khoản người dùng (Bảng 2.1).

    Quan hệ khái quát hóa Chủ hộ → Người ghi sổ (Bảng 2.2) được hiện thực bằng cách
    cho phép vai trò CHU_HO dùng mọi chức năng của NGUOI_GHI_SO (xem permissions.py).
    """

    class VaiTro(models.TextChoices):
        QUAN_TRI = "QUAN_TRI", "Quản trị viên hệ thống"
        CHU_HO = "CHU_HO", "Chủ hộ kinh doanh"
        NGUOI_GHI_SO = "NGUOI_GHI_SO", "Người ghi sổ"

    vai_tro = models.CharField(
        "vai trò", max_length=20, choices=VaiTro.choices, default=VaiTro.NGUOI_GHI_SO
    )
    ho_kinh_doanh = models.ForeignKey(
        "hokd.HoKinhDoanh",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="nguoi_dung",
        verbose_name="hộ kinh doanh",
        help_text="Chủ hộ: để trống cho đến khi tự thiết lập hồ sơ hộ. Người ghi sổ: bắt buộc.",
    )
    dia_diem_duoc_phep = models.ManyToManyField(
        "hokd.DiaDiem",
        blank=True,
        related_name="nguoi_ghi_so",
        verbose_name="địa điểm được phép ghi sổ",
        help_text="Giới hạn quyền của Người ghi sổ (UC05). Không chọn địa điểm nào = được ghi mọi địa điểm.",
    )
    so_dien_thoai = models.CharField("số điện thoại", max_length=15, blank=True)

    class Meta:
        verbose_name = "người dùng"
        verbose_name_plural = "người dùng"

    def get_full_name(self):
        """Họ trước, tên sau theo cách viết tiếng Việt."""
        return f"{self.last_name} {self.first_name}".strip()

    @property
    def la_quan_tri(self):
        return self.vai_tro == self.VaiTro.QUAN_TRI

    @property
    def la_chu_ho(self):
        return self.vai_tro == self.VaiTro.CHU_HO

    @property
    def la_nguoi_ghi_so(self):
        """Đúng với cả Chủ hộ do quan hệ kế thừa."""
        return self.vai_tro in (self.VaiTro.NGUOI_GHI_SO, self.VaiTro.CHU_HO)

    def dia_diem_gioi_han(self):
        """Danh sách mã địa điểm được phép, hoặc None nếu không bị giới hạn (UC05)."""
        if self.vai_tro != self.VaiTro.NGUOI_GHI_SO:
            return None
        return list(self.dia_diem_duoc_phep.values_list("pk", flat=True)) or None

    def clean(self):
        super().clean()
        if self.vai_tro == self.VaiTro.QUAN_TRI and self.ho_kinh_doanh_id:
            raise ValidationError(
                {"ho_kinh_doanh": "Quản trị viên không gắn với hộ kinh doanh (quyền tách biệt, Bảng 2.2)."}
            )
        if self.vai_tro == self.VaiTro.NGUOI_GHI_SO and not self.ho_kinh_doanh_id:
            raise ValidationError({"ho_kinh_doanh": "Người ghi sổ phải thuộc một hộ kinh doanh."})

    def save(self, *args, **kwargs):
        # Tài khoản tạo bằng createsuperuser là quản trị viên hệ thống.
        if self.is_superuser:
            self.vai_tro = self.VaiTro.QUAN_TRI
            self.ho_kinh_doanh = None
        super().save(*args, **kwargs)
