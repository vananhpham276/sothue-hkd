from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from hokd.models import HoKinhDoanh

from .models import NguoiDung


class NguoiDungTest(TestCase):
    def test_superuser_la_quan_tri(self):
        u = NguoiDung.objects.create_superuser("admin", "", "MatKhau@123")
        self.assertEqual(u.vai_tro, NguoiDung.VaiTro.QUAN_TRI)

    def test_nguoi_ghi_so_phai_thuoc_ho(self):
        u = NguoiDung(username="ghiso", vai_tro=NguoiDung.VaiTro.NGUOI_GHI_SO)
        u.set_password("MatKhau@123")
        with self.assertRaises(ValidationError):
            u.full_clean()

    def test_chu_ho_ke_thua_nguoi_ghi_so(self):
        u = NguoiDung(vai_tro=NguoiDung.VaiTro.CHU_HO)
        self.assertTrue(u.la_nguoi_ghi_so)


class TrangChuTest(TestCase):
    def test_chua_dang_nhap_chuyen_ve_trang_dang_nhap(self):
        r = self.client.get(reverse("trang-chu"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("dang-nhap"), r.url)

    def test_chu_ho_xem_trang_chu(self):
        ho = HoKinhDoanh.objects.create(
            ten="Tạp hóa Minh An", ma_so_thue="001234567890", ho_ten_chu_ho="Nguyễn Văn A", dia_chi_tru_so="Hà Nội"
        )
        u = NguoiDung.objects.create_user("chuho", password="MatKhau@123", vai_tro="CHU_HO", ho_kinh_doanh=ho)
        self.client.force_login(u)
        r = self.client.get(reverse("trang-chu"))
        self.assertContains(r, "Tạp hóa Minh An")
