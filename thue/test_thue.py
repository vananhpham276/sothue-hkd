import time
from datetime import date
from decimal import Decimal as D
from io import StringIO

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from accounts.models import NguoiDung
from doanhthu.models import GiaoDich
from hokd.models import DiaDiem, HoKinhDoanh, NganhNgheHo, NhomNganh, PhuongPhapNam
from hokd.services import phuong_phap_duoc_phep
from thamso.models import PhienBanThamSo, ThamSo

from .engine import DongDoanhThu, tinh_thue
from .lich import han_dang_ky_hddt, han_nop_quy
from .models import KetQuaThue, KyThue, NopThue
from .services import (LoiNghiepVu, can_tinh_lai, chot_ky, cong_no, doi_chieu_nam, mo_lai_ky, tinh_quy, tinh_va_luu)

TR = 1_000_000
PP = PhuongPhapNam.PhuongPhap


def dong(dt, gtgt="0.01", giam="1", tncn="0.005", dd=1, ng=1, **kw):
    return DongDoanhThu(dd, ng, D(gtgt), D(giam), D(tncn), D(dt), **{k: D(v) for k, v in kw.items()})


class EngineTest(SimpleTestCase):
    def test_muc_tru_uu_tien_thue_suat_cao(self):
        kq = tinh_thue([dong(800 * TR), dong(400 * TR, gtgt="0.05", tncn="0.02", ng=2)], D(1000 * TR))
        tru = {d.dong.nganh_id: d.muc_tru for d in kq.dong}
        self.assertEqual(tru, {2: 400 * TR, 1: 600 * TR})
        self.assertEqual(kq.tong("thue_tncn"), 1 * TR)
        self.assertEqual(kq.muc_tru_con_lai, 0)

    def test_muc_tru_uu_tien_dong_khong_bi_san_khau_tru(self):
        kq = tinh_thue([dong(700 * TR, dd=1, doanh_thu_san=100 * TR, tncn_san=500_000), dong(500 * TR, dd=2)], D(1000 * TR))
        self.assertEqual({d.dong.dia_diem_id: d.muc_tru for d in kq.dong}, {2: 500 * TR, 1: 500 * TR})
        self.assertEqual((kq.tong("thue_tncn"), kq.tong("tncn_nop_thua")), (500_000, 0))

    def test_san_da_khau_tru(self):
        kq = tinh_thue([dong(300 * TR, doanh_thu_san=100 * TR, gtgt_san=1 * TR, tncn_san=500_000)], D(0))
        self.assertEqual(kq.tong("thue_gtgt"), 2 * TR)  # chỉ 200 triệu tự khai
        self.assertEqual(kq.tong("tncn_phat_sinh"), 1_500_000)
        self.assertEqual(kq.tong("thue_tncn"), 1 * TR)

    def test_san_khau_tru_vuot_la_nop_thua(self):
        kq = tinh_thue([dong(100 * TR, doanh_thu_san=100 * TR, tncn_san=500_000)], D(1000 * TR))
        self.assertEqual((kq.tong("thue_tncn"), kq.tong("tncn_nop_thua")), (0, 500_000))

    def test_lam_tron_tung_dong(self):
        kq = tinh_thue([dong(150), dong(150, ng=2)], D(0))  # 1,5 đồng mỗi dòng → 2 + 2
        self.assertEqual(kq.tong("thue_gtgt"), 4)


class CoSo(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("khoi_tao_du_lieu", stdout=StringIO())
        cls.ho = HoKinhDoanh.objects.create(ten="Tạp hóa", ma_so_thue="0101234567", ho_ten_chu_ho="A", dia_chi_tru_so="HN")
        cls.chu = NguoiDung.objects.create_user("chu", password="x", vai_tro="CHU_HO", ho_kinh_doanh=cls.ho)
        cls.dd = DiaDiem.objects.create(ho=cls.ho, ten="Trụ sở", dia_chi="HN", la_tru_so=True)
        cls.hang = cls.nganh("Bán lẻ", "PHAN_PHOI", True)

    @classmethod
    def nganh(cls, ten, nhom, giam=False):
        return NganhNgheHo.objects.create(ho=cls.ho, ten_nganh=ten, nhom_nganh=NhomNganh.objects.get(ma=nhom), thuoc_dien_giam_gtgt=giam)

    def pp(self, nam=2026, tu_dau=True, phuong_phap=PP.TY_LE_DOANH_THU):
        return PhuongPhapNam.objects.create(ho=self.ho, nam=nam, phuong_phap=phuong_phap, tren_nguong_tu_dau_nam=tu_dau)

    def ban(self, ngay, trieu, **kw):
        kw = {"dia_diem": self.dd, "nganh": self.hang, **kw}
        return GiaoDich.objects.create(ho=self.ho, ngay_phat_sinh=ngay, so_tien=D(trieu) * TR, **kw)

    def tinh_chot(self, quy, nam=2026):
        kq = tinh_va_luu(self.ho, nam, quy, self.chu)
        chot_ky(kq.ky, self.chu, hom_nay=date(nam + 1, 2, 1))
        kq.refresh_from_db()
        return kq


class ViDuA4Test(CoSo):
    """Bảng A.4 của báo cáo, đúng từng quý."""

    def test_vi_du_a4(self):
        self.pp()
        for thang, dt in ((2, 500), (5, 600), (8, 650), (11, 650)):
            self.ban(date(2026, thang, 10), dt)
        mong_doi = [(4 * TR, 0), (4_800_000, 500_000), (5_200_000, 3_250_000), (5_200_000, 3_250_000)]
        for quy, (gtgt, tncn) in enumerate(mong_doi, 1):
            kq = self.tinh_chot(quy)
            self.assertEqual((kq.thue_gtgt, kq.thue_tncn), (gtgt, tncn), f"quý {quy}")
        nam = doi_chieu_nam(self.ho, 2026)["dong"]
        self.assertEqual([d["phai_nop"] for d in nam], [19_200_000, 7 * TR])
        self.assertEqual(sum(d["thieu"] for d in nam), 26_200_000)


class QuyTest(CoSo):
    def test_ranh_gioi_dung_1_ty_chua_co_nghia_vu(self):
        self.pp(tu_dau=False)
        self.ban(date(2026, 1, 5), 1000)
        kq = tinh_quy(self.ho, 2026, 1).truong
        self.assertFalse(kq["co_nghia_vu"])
        self.assertEqual(kq["thue_gtgt"], 0)

    def test_ranh_gioi_3_ty(self):
        self.pp()
        self.ban(date(2026, 1, 5), 3000)
        self.assertFalse(tinh_quy(self.ho, 2026, 1).truong["vuot_nhom_2"])
        GiaoDich.objects.create(ho=self.ho, ngay_phat_sinh=date(2026, 1, 6), so_tien=1, dia_diem=self.dd, nganh=self.hang)
        self.assertTrue(tinh_quy(self.ho, 2026, 1).truong["vuot_nhom_2"])

    def test_vuot_nguong_giua_nam_tinh_tu_dau_nam(self):
        self.pp(tu_dau=False)
        self.ban(date(2026, 2, 1), 400)
        self.ban(date(2026, 5, 1), 500)
        self.ban(date(2026, 8, 1), 300)
        self.ban(date(2026, 11, 1), 100)
        self.assertFalse(self.tinh_chot(1).co_nghia_vu)
        self.assertFalse(self.tinh_chot(2).co_nghia_vu)
        q3 = self.tinh_chot(3)
        self.assertEqual(q3.tinh_tu_ngay, date(2026, 1, 1))
        self.assertEqual((q3.thue_gtgt, q3.thue_tncn), (9_600_000, 1 * TR))
        q4 = self.tinh_chot(4)
        self.assertEqual((q4.thue_gtgt, q4.thue_tncn), (800_000, 500_000))

    def test_nhieu_dia_diem_tach_dong(self):
        self.pp()
        dd2 = DiaDiem.objects.create(ho=self.ho, ten="CN2", dia_chi="HN")
        self.ban(date(2026, 1, 5), 700)
        self.ban(date(2026, 1, 5), 600, dia_diem=dd2)
        kq = tinh_va_luu(self.ho, 2026, 1, self.chu)
        ct = {c.dia_diem_id: (c.thue_gtgt, c.muc_tru_phan_bo) for c in kq.chi_tiet.all()}
        self.assertEqual(ct, {self.dd.pk: (5_600_000, 700 * TR), dd2.pk: (4_800_000, 300 * TR)})

    def test_het_giam_gtgt_tu_2027(self):
        self.pp()
        self.pp(2027)
        self.ban(date(2026, 12, 31), 100)
        self.ban(date(2027, 1, 1), 100)
        self.assertEqual(tinh_quy(self.ho, 2026, 4).truong["thue_gtgt"], 800_000)
        self.assertEqual(tinh_quy(self.ho, 2027, 1).truong["thue_gtgt"], 1 * TR)

    def test_giao_dich_huy_khong_tinh(self):
        self.pp()
        self.ban(date(2026, 1, 5), 100, da_huy=True, ly_do_huy="nhầm")
        self.assertEqual(tinh_quy(self.ho, 2026, 1).truong["thue_gtgt"], 0)

    def test_dieu_kien(self):
        with self.assertRaisesMessage(LoiNghiepVu, "Chưa chọn phương pháp"):
            tinh_quy(self.ho, 2026, 1)
        self.pp()
        self.ban(date(2026, 1, 5), 100)
        with self.assertRaisesMessage(LoiNghiepVu, "Quý 1/2026 chưa chốt"):
            tinh_quy(self.ho, 2026, 2)

    def test_hieu_nang_10000_giao_dich(self):
        self.pp()
        GiaoDich.objects.bulk_create(
            GiaoDich(ho=self.ho, ngay_phat_sinh=date(2026, 1 + i % 3, 1 + i % 28), so_tien=100_000 + i, dia_diem=self.dd, nganh=self.hang)
            for i in range(10_000)
        )
        t = time.perf_counter()
        tinh_va_luu(self.ho, 2026, 1, self.chu)
        self.assertLess(time.perf_counter() - t, 2)


class ChotKyTest(CoSo):
    def setUp(self):
        self.pp()
        self.gd = self.ban(date(2026, 2, 1), 1200)

    def test_khong_chot_khi_quy_chua_ket_thuc(self):
        kq = tinh_va_luu(self.ho, 2026, 1, self.chu)
        with self.assertRaisesMessage(LoiNghiepVu, "chưa kết thúc"):
            chot_ky(kq.ky, self.chu, hom_nay=date(2026, 3, 31))

    def test_du_lieu_doi_phai_tinh_lai(self):
        kq = tinh_va_luu(self.ho, 2026, 1, self.chu)
        self.ban(date(2026, 3, 1), 10)
        with self.assertRaisesMessage(LoiNghiepVu, "Hãy tính lại"):
            chot_ky(kq.ky, self.chu)

    def test_doi_tham_so_danh_dau_tam_tinh_nhung_khong_doi_ky_da_chot(self):
        kq = self.tinh_chot(1)
        self.ban(date(2026, 5, 1), 100)
        q2 = tinh_va_luu(self.ho, 2026, 2, self.chu)
        self.assertFalse(can_tinh_lai(q2.ky))
        PhienBanThamSo.objects.create(
            tham_so=ThamSo.objects.get(ma="TY_LE_GTGT_PHAN_PHOI"), gia_tri=D("0.02"), hieu_luc_tu=date(2026, 4, 1), can_cu="Giả định")
        self.assertTrue(can_tinh_lai(q2.ky))
        kq.refresh_from_db()
        self.assertEqual(kq.thue_gtgt, 9_600_000)

    def test_mo_lai_va_chot_lai(self):
        q1 = self.tinh_chot(1)
        self.ban(date(2026, 5, 1), 100)
        self.tinh_chot(2)
        self.gd.refresh_from_db()
        self.assertTrue(self.gd.ky_da_chot())
        with self.assertRaisesMessage(LoiNghiepVu, "lý do"):
            mo_lai_ky(q1.ky, self.chu, " ")
        mo_lai_ky(KyThue.objects.get(pk=q1.ky_id), self.chu, "Sót hóa đơn")
        self.assertFalse(self.gd.ky_da_chot())
        self.ban(date(2026, 3, 1), 100)
        kq = tinh_va_luu(self.ho, 2026, 1, self.chu)
        self.assertEqual(kq.phien_ban, 2)
        self.assertEqual(chot_ky(kq.ky, self.chu, hom_nay=date(2027, 1, 1)), [2])
        self.assertEqual(q1.ky.ket_qua.filter(trang_thai=KetQuaThue.TrangThai.LICH_SU).count(), 1)

    def test_khoa_quy_truoc_khi_quy_sau_da_chot(self):
        GiaoDich.objects.all().delete()
        self.ban(date(2026, 5, 1), 100)
        self.tinh_chot(2)
        self.assertTrue(GiaoDich(ho=self.ho, ngay_phat_sinh=date(2026, 1, 1)).ky_da_chot())

    def test_cong_no(self):
        kq = self.tinh_chot(1)
        NopThue.objects.create(ho=self.ho, ky=kq.ky, sac_thue="GTGT", so_tien=9 * TR, ngay_nop=date(2026, 4, 20))
        self.assertEqual([d["con_lai"] for d in cong_no(kq.ky)], [600_000, 1 * TR])


class LichTest(CoSo):
    def test_han_nop(self):
        self.assertEqual(han_nop_quy(2026, 1), date(2026, 5, 4))  # 30/4, 1/5 nghỉ lễ; 2–3/5 cuối tuần
        self.assertEqual(han_nop_quy(2026, 2), date(2026, 7, 31))
        self.assertEqual(han_nop_quy(2026, 3), date(2026, 11, 2))  # ví dụ trong R16
        self.assertEqual(han_nop_quy(2026, 4), date(2027, 2, 1))

    def test_han_hddt(self):
        self.assertEqual(han_dang_ky_hddt(2026, 3), date(2026, 10, 30))


class PhuongPhapTest(CoSo):
    """Bảng 2.10."""

    def test_th1(self):
        self.assertEqual(len(phuong_phap_duoc_phep(self.ho, 2026)[0]), 2)

    def test_th2_th3(self):
        self.pp()
        self.ban(date(2026, 1, 5), 3000)
        self.assertEqual(len(phuong_phap_duoc_phep(self.ho, 2027)[0]), 2)
        self.ban(date(2026, 1, 6), 1)
        self.assertEqual(phuong_phap_duoc_phep(self.ho, 2027)[0], [PP.THU_NHAP_TINH_THUE])

    def test_th4_th5(self):
        self.pp(2026, phuong_phap=PP.THU_NHAP_TINH_THUE)
        self.assertEqual(phuong_phap_duoc_phep(self.ho, 2027)[0], [PP.THU_NHAP_TINH_THUE])
        self.pp(2027, phuong_phap=PP.THU_NHAP_TINH_THUE)
        self.assertEqual(len(phuong_phap_duoc_phep(self.ho, 2028)[0]), 2)
