"""Kiểm thử qua giao diện: phân quyền, tách dữ liệu theo hộ, các luồng chính."""
from datetime import date
from decimal import Decimal as D
from io import BytesIO, StringIO
from unittest import mock

from django.core.management import call_command
from django.test import override_settings
from django.urls import reverse
from openpyxl import load_workbook

from accounts.models import NguoiDung
from doanhthu.models import GiaoDich
from hokd.models import DiaDiem, HoKinhDoanh, NganhNgheHo, NhomNganh
from nhatky.management.commands.nhac_han import nhac_han
from nhatky.models import NhatKy, ThongBao
from thamso.models import PhienBanThamSo, ThamSo

from .models import KyThue, NopThue
from .test_thue import TR, CoSo


class ManHinhTest(CoSo):
    def setUp(self):
        for m in ("django.utils.timezone.localdate",):
            p = mock.patch(m, return_value=date(2027, 1, 5))
            p.start()
            self.addCleanup(p.stop)
        self.client.force_login(self.chu)

    def dl(self, **kw):
        return {"ngay_phat_sinh": "2026-02-01", "so_tien": "1.500.000", "nganh": self.hang.pk, "dia_diem": self.dd.pk,
                "kenh_ban": "TRUC_TIEP", **kw}

    def gui(self, ten, /, *a, **dl):
        return self.client.post(reverse(ten, args=a), dl, follow=True)

    def test_moi_trang_mo_duoc(self):
        self.pp()
        self.ban(date(2026, 2, 1), 1200)
        self.tinh_chot(1)
        for ten, a in (("trang-chu", ()), ("giao-dich", ()), ("ghi-doanh-thu", ()), ("ky-thue", ()), ("quy", (2026, 1)), ("quy", (2026, 2)),
                       ("nop-thue", ()), ("so-s2a", ()), ("bao-cao", ()), ("ho-so", ()), ("ho-sua", ()), ("phuong-phap", ()), ("phuong-phap", (2026,)),
                       ("ghi-so", ()), ("doi-chieu", ()), ("nhat-ky", ()), ("thong-bao", ()), ("doi-mat-khau", ()), ("thanh-phan-them", ("nganh",)),
                       ("thanh-phan-sua", ("dia-diem", self.dd.pk))):
            self.assertEqual(self.client.get(reverse(ten, args=a)).status_code, 200, ten)
        for loai in ("thang", "quy", "nam"):
            self.assertEqual(self.client.get(reverse("so-s2a"), {"nam": 2026, "loai": loai, "so": 1}).status_code, 200)

    def test_trang_chu_nhac_viec_ca_nam_truoc(self):
        self.pp()
        self.ban(date(2026, 2, 1), 1200)
        self.ban(date(2026, 11, 10), 100)
        ky = self.tinh_chot(1).ky
        r = self.client.get(reverse("trang-chu"))
        self.assertEqual([(v["loai"], v["nam"], v.get("quy")) for v in r.context["viec"]],
                         [("phuong_phap", 2027, None), ("nop", 2026, 1), ("chot", 2026, 4)])
        self.assertContains(r, "10.600.000")
        self.assertContains(r, "Còn 27 ngày")
        for thue, tien in (("GTGT", 9_600_000), ("TNCN", 1_000_000)):
            NopThue.objects.create(ho=self.ho, ky=ky, dia_diem=self.dd, sac_thue=thue, so_tien=tien, ngay_nop=date(2026, 4, 20))
        self.assertNotContains(self.client.get(reverse("trang-chu")), "Quý 1/2026")

    def test_nop_thua_mot_sac_thue_khong_che_khoan_con_thieu(self):
        self.pp()
        self.ban(date(2026, 2, 1), 1200)
        ky = self.tinh_chot(1).ky
        NopThue.objects.create(ho=self.ho, ky=ky, dia_diem=self.dd, sac_thue="GTGT", so_tien=20_000_000, ngay_nop=date(2026, 4, 20))
        d = self.client.get(reverse("ky-thue"), {"nam": 2026}).context["ds"][0]
        self.assertEqual((d["nhan"], d["con_lai"]), ("Quá hạn", 1_000_000))
        self.gui("mo-lai-quy", 2026, 1, ly_do="Khai bổ sung")
        self.assertEqual(self.client.get(reverse("ky-thue"), {"nam": 2026}).context["ds"][0]["nhan"], "Đang mở lại")

    def test_ghi_sua_huy_va_nhat_ky(self):
        self.gui("ghi-doanh-thu", **self.dl())
        gd = GiaoDich.objects.get()
        self.assertEqual(gd.so_tien, 1_500_000)
        self.gui("sua-doanh-thu", gd.pk, **self.dl(so_tien="2000000"))
        nk = NhatKy.objects.get(hanh_dong="SUA")
        self.assertEqual((nk.gia_tri_cu["so_tien"], nk.gia_tri_moi["so_tien"]), ("1500000", "2000000"))
        self.gui("huy-doanh-thu", gd.pk, ly_do="")
        gd.refresh_from_db()
        self.assertFalse(gd.da_huy)
        self.gui("huy-doanh-thu", gd.pk, ly_do="Nhập nhầm")
        gd.refresh_from_db()
        self.assertTrue(gd.da_huy)

    def test_dien_san_khi_chi_co_mot_lua_chon(self):
        r = self.client.get(reverse("ghi-doanh-thu"))
        self.assertContains(r, 'value="2027-01-05"')
        self.assertContains(r, f'<option value="{self.hang.pk}" selected>')
        self.assertContains(self.client.get(reverse("nop-thue")), 'value="2027-01-05"')

    def test_du_lieu_khong_hop_le(self):
        for sai in ({"so_tien": "0"}, {"so_tien": "1.5"}, {"ngay_phat_sinh": "2027-02-01"}, {"so_hoa_don": "A1"}, {"thue_gtgt_san_khau_tru": "100"}):
            self.gui("ghi-doanh-thu", **self.dl(**sai))
            self.assertEqual(GiaoDich.objects.count(), 0, sai)

    def test_hoa_don_trung_phai_xac_nhan(self):
        self.gui("ghi-doanh-thu", **self.dl(so_hoa_don="7"))
        self.assertContains(self.gui("ghi-doanh-thu", **self.dl(so_hoa_don="7")), "trùng với giao dịch khác")
        self.gui("ghi-doanh-thu", **self.dl(so_hoa_don="7", xac_nhan_trung="on"))
        self.assertEqual(GiaoDich.objects.count(), 2)

    def test_canh_bao_mot_lan(self):
        self.gui("ghi-doanh-thu", **self.dl(so_tien="1000000000"))
        self.assertEqual(ThongBao.objects.count(), 0)
        for _ in range(2):
            self.gui("ghi-doanh-thu", **self.dl())
        self.assertEqual(ThongBao.objects.get().han, date(2026, 4, 30))
        self.gui("ghi-doanh-thu", **self.dl(so_tien="2000000000"))
        self.assertEqual(ThongBao.objects.filter(loai="VUOT_3_TY").count(), 1)

    def test_luong_thue_va_khoa_ky(self):
        self.gui("phuong-phap", 2026, phuong_phap="TY_LE_DOANH_THU", tren_nguong_tu_dau_nam="on")
        self.gui("ghi-doanh-thu", **self.dl(so_tien="1.200.000.000"))
        gd = GiaoDich.objects.get()
        self.assertContains(self.gui("tinh-quy", 2026, 1), "9.600.000")
        self.gui("chot-quy", 2026, 1)
        ky = KyThue.objects.get()
        self.assertEqual(ky.trang_thai, "DA_CHOT")
        self.gui("sua-doanh-thu", gd.pk, **self.dl(so_tien="1", ngay_phat_sinh="2026-05-01"))
        self.gui("huy-doanh-thu", gd.pk, ly_do="x")
        self.gui("ghi-doanh-thu", **self.dl())
        gd.refresh_from_db()
        self.assertEqual((gd.so_tien, gd.da_huy, GiaoDich.objects.count()), (1200 * TR, False, 1))
        self.gui("phuong-phap", 2026, phuong_phap="THU_NHAP_TINH_THUE")
        self.assertEqual(self.ho.phuong_phap_nam.get().phuong_phap, "TY_LE_DOANH_THU")
        self.gui("nop-thue", ky=ky.pk, sac_thue="GTGT", dia_diem=self.dd.pk, so_tien="9.600.000", ngay_nop="2026-04-20")
        self.assertEqual(NopThue.objects.get().so_tien, 9_600_000)
        self.gui("mo-lai-quy", 2026, 1, ly_do="Khai bổ sung")
        self.gui("ghi-doanh-thu", **self.dl())
        self.assertEqual(GiaoDich.objects.count(), 2)

    def test_khong_doi_nhom_nganh_khi_ky_da_chot(self):
        self.pp()
        self.ban(date(2026, 2, 1), 1200)
        self.tinh_chot(1)
        khac = NhomNganh.objects.get(ma="DICH_VU")
        r = self.gui("thanh-phan-sua", "nganh", self.hang.pk, ten_nganh="Bán lẻ", nhom_nganh=khac.pk, dang_hoat_dong="on")
        self.assertContains(r, "không đổi được nhóm tỷ lệ")

    def test_so_s2a_excel(self):
        self.pp()
        self.ban(date(2026, 2, 1), 1200, dien_giai="=1+1")
        self.tinh_chot(1)
        r = self.client.get(reverse("so-s2a"), {"nam": 2026, "loai": "quy", "so": 1, "xuat": "excel"})
        o = [[c.value for c in h] for h in load_workbook(BytesIO(r.content)).active.iter_rows(max_col=4)]
        gia_tri = {h[2]: h[3] for h in o if h[2]}
        self.assertEqual(gia_tri["TỔNG DOANH THU"], 1200 * TR)
        self.assertEqual(gia_tri["TỔNG SỐ THUẾ GTGT PHẢI NỘP"], 9_600_000)
        self.assertIn("'=1+1", gia_tri)

    def test_tach_du_lieu_theo_ho(self):
        gd = self.ban(date(2026, 2, 1), 10)
        ho2 = HoKinhDoanh.objects.create(ten="Hộ khác", ma_so_thue="0109999999", ho_ten_chu_ho="B", dia_chi_tru_so="HN")
        self.client.force_login(NguoiDung.objects.create_user("chu2", password="x", vai_tro="CHU_HO", ho_kinh_doanh=ho2))
        self.assertEqual(self.client.get(reverse("sua-doanh-thu", args=[gd.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("huy-doanh-thu", args=[gd.pk]), {"ly_do": "x"}).status_code, 404)
        self.assertEqual(self.client.get(reverse("thanh-phan-sua", args=["nganh", self.hang.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse("giao-dich")), "10.000.000")

    def test_khong_gui_duoc_ma_cua_ho_khac(self):
        ho2 = HoKinhDoanh.objects.create(ten="Hộ khác", ma_so_thue="0109999999", ho_ten_chu_ho="B", dia_chi_tru_so="HN")
        dd2 = DiaDiem.objects.create(ho=ho2, ten="X", dia_chi="HN")
        ng2 = NganhNgheHo.objects.create(ho=ho2, ten_nganh="X", nhom_nganh=NhomNganh.objects.first())
        ky2 = KyThue.objects.create(ho=ho2, nam=2026, quy=1, trang_thai="DA_CHOT")
        self.assertContains(self.gui("ghi-doanh-thu", **self.dl(dia_diem=dd2.pk)), "is-invalid")
        self.gui("ghi-doanh-thu", **self.dl(nganh=ng2.pk))
        self.gui("nop-thue", ky=ky2.pk, sac_thue="GTGT", dia_diem=self.dd.pk, so_tien="1", ngay_nop="2026-04-20")
        self.gui("ghi-so", username="ghi", password1="MatKhau@987", password2="MatKhau@987", dia_diem_duoc_phep=[dd2.pk])
        self.assertEqual((GiaoDich.objects.count(), NopThue.objects.count(), NguoiDung.objects.filter(username="ghi").count()), (0, 0, 0))

    def test_nguoi_ghi_so_bi_gioi_han(self):
        dd2 = DiaDiem.objects.create(ho=self.ho, ten="CN2", dia_chi="HN")
        gd = self.ban(date(2026, 2, 1), 10)
        self.gui("ghi-so", username="ghi", password1="MatKhau@987", password2="MatKhau@987", dia_diem_duoc_phep=[dd2.pk])
        ghi = NguoiDung.objects.get(username="ghi")
        self.assertEqual((ghi.vai_tro, ghi.ho_kinh_doanh), ("NGUOI_GHI_SO", self.ho))
        self.client.force_login(ghi)
        for ten in ("ky-thue", "phuong-phap", "ghi-so", "nhat-ky", "ho-so", "doi-chieu", "thong-bao", "tham-so", "chu-ho"):
            self.assertEqual(self.client.get(reverse(ten)).status_code, 403, ten)
        self.assertEqual(self.client.get(reverse("sua-doanh-thu", args=[gd.pk])).status_code, 404)
        self.gui("ghi-doanh-thu", **self.dl())
        self.assertEqual(GiaoDich.objects.count(), 1)
        self.gui("ghi-doanh-thu", **self.dl(dia_diem=dd2.pk))
        self.assertEqual(GiaoDich.objects.count(), 2)
        for ten in ("trang-chu", "bao-cao", "so-s2a", "nop-thue"):
            self.assertNotContains(self.client.get(reverse(ten), {"nam": 2026}), "10.000.000")

    def test_quan_tri(self):
        qt = NguoiDung.objects.create_superuser("qt", "", "x")
        self.pp()
        self.ban(date(2026, 2, 1), 1200)
        self.tinh_chot(1)
        self.client.force_login(qt)
        self.assertEqual(self.client.get(reverse("giao-dich")).status_code, 403)
        self.assertEqual(self.client.get(reverse("tham-so")).status_code, 200)
        self.assertEqual(self.client.get("/quan-tri/hokd/hokinhdoanh/%d/change/" % self.ho.pk).status_code, 200)
        self.assertEqual(self.client.post("/quan-tri/doanhthu/giaodich/add/", {}).status_code, 403)
        ts = ThamSo.objects.get(ma="TY_LE_GTGT_PHAN_PHOI")
        cu = ts.phien_ban.get()
        self.gui("tham-so-chi-tiet", ts.pk, gia_tri="0.02", hieu_luc_tu="2026-03-01", can_cu="Giả định")
        moi = ts.phien_ban.first()
        self.assertEqual(moi.gia_tri, D("0.02"))
        self.assertEqual(ThongBao.objects.filter(loai="THAM_SO", ho=self.ho).count(), 1)
        self.gui("tham-so-thu-hoi", moi.pk)
        cu.refresh_from_db()
        self.assertIsNone(cu.hieu_luc_den)
        self.assertEqual(PhienBanThamSo.objects.filter(tham_so=ts).count(), 1)
        self.gui("chu-ho", username="moi", password1="MatKhau@987", password2="MatKhau@987")
        self.gui("chu-ho-khoa", NguoiDung.objects.get(username="moi").pk)
        self.assertFalse(self.client.login(username="moi", password="MatKhau@987"))

    def test_chu_ho_moi_tao_ho_so(self):
        u = NguoiDung.objects.create_user("moi", password="x", vai_tro="CHU_HO")
        self.client.force_login(u)
        self.assertRedirects(self.client.get(reverse("giao-dich")), reverse("ho-so"))
        self.gui("ho-so", ten="Hộ mới", ma_so_thue="0108888888", ho_ten_chu_ho="C", dia_chi_tru_so="HN", trang_thai="HOAT_DONG")
        u.refresh_from_db()
        self.gui("thanh-phan-them", "nganh", ten_nganh="N", nhom_nganh=NhomNganh.objects.first().pk, dang_hoat_dong="on")
        self.gui("thanh-phan-them", "dia-diem", ten="D", dia_chi="HN", trang_thai="HOAT_DONG")
        self.assertEqual((NganhNgheHo.objects.filter(ho=u.ho_kinh_doanh).count(), u.ho_kinh_doanh.dia_diem.count()), (1, 1))

    def test_dia_diem_tam_ngung(self):
        self.dd.trang_thai, self.dd.tam_ngung_tu, self.dd.tam_ngung_den = "TAM_NGUNG", date(2026, 1, 1), date(2026, 3, 31)
        self.dd.save()
        self.gui("ghi-doanh-thu", **self.dl())
        self.assertEqual(GiaoDich.objects.count(), 0)
        self.gui("ghi-doanh-thu", **self.dl(ngay_phat_sinh="2026-04-01"))
        self.assertEqual(GiaoDich.objects.count(), 1)

    def test_nhac_han(self):
        self.pp()
        self.ho.ngay_dang_ky_hddt = None
        self.ban(date(2026, 11, 1), 1200)
        self.assertEqual(nhac_han(date(2027, 1, 10)), 0)
        self.assertEqual(nhac_han(date(2027, 1, 28)), 2)  # hạn 30/01 HĐĐT, 01/02 nộp thuế
        self.assertEqual(nhac_han(date(2027, 1, 29)), 0)
        ThongBao.objects.all().delete()
        DiaDiem.objects.update(trang_thai="TAM_NGUNG", tam_ngung_tu=date(2026, 10, 1))
        nhac_han(date(2027, 1, 28))
        self.assertFalse(ThongBao.objects.filter(loai="HAN_NOP").exists())

    @override_settings(DEBUG=True)
    def test_du_lieu_demo(self):
        call_command("tao_du_lieu_demo", stdout=StringIO())
        call_command("tao_du_lieu_demo", "--lam-lai", stdout=StringIO())
        kq = [(k.ket_qua.get().thue_gtgt, k.ket_qua.get().thue_tncn) for k in KyThue.objects.filter(ho__ma_so_thue="0100000001").order_by("quy")]
        self.assertEqual(kq, [(4 * TR, 0), (4_800_000, 500_000), (5_200_000, 3_250_000)])
