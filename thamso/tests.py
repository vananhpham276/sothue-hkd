from datetime import date
from decimal import Decimal
from io import StringIO

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase

from .models import PhienBanThamSo, ThamSo
from .services import ThieuThamSo, lay_gia_tri


class KhoiTaoDuLieuTest(TestCase):
    def test_nap_tham_so_bang_A5_va_chay_lai_khong_trung(self):
        call_command("khoi_tao_du_lieu", stdout=StringIO())
        so_luong = PhienBanThamSo.objects.count()
        call_command("khoi_tao_du_lieu", stdout=StringIO())
        self.assertEqual(PhienBanThamSo.objects.count(), so_luong)
        self.assertEqual(lay_gia_tri("NGUONG_KHONG_CHIU_THUE", date(2026, 6, 1)), Decimal("1000000000"))
        self.assertEqual(lay_gia_tri("TY_LE_GTGT_PHAN_PHOI", date(2026, 6, 1)), Decimal("0.01"))
        self.assertEqual(lay_gia_tri("THUE_SUAT_TNCN_PHAN_PHOI", date(2026, 6, 1)), Decimal("0.005"))


class PhienBanThamSoTest(TestCase):
    def setUp(self):
        self.ts = ThamSo.objects.create(ma="HE_SO_GIAM_GTGT", ten="Hệ số giảm", kieu=ThamSo.Kieu.HE_SO)
        PhienBanThamSo.objects.create(
            tham_so=self.ts, gia_tri=Decimal("0.8"), hieu_luc_tu=date(2025, 7, 1),
            hieu_luc_den=date(2026, 12, 31), can_cu="NQ 204/2025/QH15",
        )

    def test_tra_cuu_theo_ngay_hieu_luc(self):
        self.assertEqual(lay_gia_tri("HE_SO_GIAM_GTGT", date(2026, 12, 31)), Decimal("0.8"))

    def test_het_hieu_luc_dung_gia_tri_mac_dinh(self):
        self.assertEqual(lay_gia_tri("HE_SO_GIAM_GTGT", date(2027, 1, 1), mac_dinh=Decimal("1")), Decimal("1"))

    def test_thieu_tham_so_bat_buoc(self):
        with self.assertRaises(ThieuThamSo):
            lay_gia_tri("HE_SO_GIAM_GTGT", date(2027, 1, 1))

    def test_tu_choi_chong_lan(self):
        pb = PhienBanThamSo(tham_so=self.ts, gia_tri=Decimal("0.9"), hieu_luc_tu=date(2026, 6, 1), can_cu="X")
        with self.assertRaises(ValidationError):
            pb.full_clean()

    def test_tu_choi_thieu_can_cu(self):
        pb = PhienBanThamSo(tham_so=self.ts, gia_tri=Decimal("0.9"), hieu_luc_tu=date(2027, 1, 1), can_cu="  ")
        with self.assertRaises(ValidationError):
            pb.full_clean()

    def test_them_phien_ban_moi_tu_dong_dong_phien_ban_dang_mo(self):
        ts = ThamSo.objects.create(ma="NGUONG_KHONG_CHIU_THUE", ten="Ngưỡng", kieu=ThamSo.Kieu.TIEN)
        cu = PhienBanThamSo.objects.create(
            tham_so=ts, gia_tri=Decimal("500000000"), hieu_luc_tu=date(2026, 1, 1), can_cu="NĐ 68/2026"
        )
        moi = PhienBanThamSo(tham_so=ts, gia_tri=Decimal("1000000000"), hieu_luc_tu=date(2027, 1, 1), can_cu="Giả định")
        moi.full_clean()
        moi.save()
        cu.refresh_from_db()
        self.assertEqual(cu.hieu_luc_den, date(2026, 12, 31))
        self.assertEqual(lay_gia_tri("NGUONG_KHONG_CHIU_THUE", date(2026, 12, 31)), Decimal("500000000"))
        self.assertEqual(lay_gia_tri("NGUONG_KHONG_CHIU_THUE", date(2027, 1, 1)), Decimal("1000000000"))
