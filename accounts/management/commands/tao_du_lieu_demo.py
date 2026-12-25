"""Tạo dữ liệu demo năm 2026 (giả lập hoàn toàn) cho hai hộ kinh doanh.

    python manage.py tao_du_lieu_demo           # tạo, bỏ qua nếu đã có
    python manage.py tao_du_lieu_demo --lam-lai # xóa hai hộ demo rồi tạo lại

Tài khoản (chỉ dùng trên máy phát triển, lệnh từ chối chạy khi DJANGO_DEBUG=0):
    demo_quantri   quản trị viên
    demo_taphoa    chủ hộ tạp hóa, đúng ví dụ Bảng A.4
    demo_quanan    chủ hộ quán ăn: 2 ngành, 2 địa điểm, bán qua sàn, vượt 01 tỷ trong quý 3
    demo_ghiso     người ghi sổ của quán ăn, chỉ được ghi Chi nhánh 2
Mật khẩu chung: xem hằng MAT_KHAU bên dưới.
"""
import random
from datetime import date, timedelta

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import NguoiDung
from doanhthu.models import GiaoDich
from doanhthu.services import canh_bao_vuot_nguong
from hokd.models import DiaDiem, HoKinhDoanh, NganhNgheHo, NhomNganh, PhuongPhapNam
from nhatky.management.commands.nhac_han import nhac_han
from nhatky.models import NhatKy
from thue.lich import cuoi_quy, dau_quy, han_nop_quy
from thue.models import KyThue, NopThue
from thue.services import chot_ky, tinh_va_luu

MAT_KHAU = "Demo@2026"
TR = 1_000_000
MST = ("0100000001", "0100000002")
KENH = GiaoDich.KenhBan


class Command(BaseCommand):
    help = "Tạo dữ liệu demo năm 2026 cho hai hộ kinh doanh."

    def add_arguments(self, parser):
        parser.add_argument("--lam-lai", action="store_true", help="Xóa hai hộ demo rồi tạo lại.")

    @transaction.atomic
    def handle(self, *args, **o):
        if not settings.DEBUG:
            raise CommandError("Chỉ tạo dữ liệu demo trên máy phát triển (DJANGO_DEBUG=1).")
        cu = HoKinhDoanh.objects.filter(ma_so_thue__in=MST)
        if cu.exists():
            if not o["lam_lai"]:
                self.stdout.write("Dữ liệu demo đã có. Dùng --lam-lai để tạo lại.")
                return
            self._xoa(cu)
        call_command("khoi_tao_du_lieu", stdout=self.stdout)
        self.rd = random.Random(2026)  # cố định để lần nào cũng ra cùng số liệu
        self.hom_nay = min(timezone.localdate(), date(2026, 12, 31))
        if not NguoiDung.objects.filter(username="demo_quantri").exists():
            NguoiDung.objects.create_superuser("demo_quantri", "", MAT_KHAU)
        self._tap_hoa()
        self._quan_an()
        nhac_han(timezone.localdate())
        self.stdout.write(self.style.SUCCESS(f"Đã tạo {GiaoDich.objects.filter(ho__ma_so_thue__in=MST).count()} giao dịch demo."))

    def _xoa(self, ho):
        NopThue.objects.filter(ho__in=ho).delete()
        KyThue.objects.filter(ho__in=ho).delete()
        GiaoDich.objects.filter(ho__in=ho).delete()
        NhatKy.objects.filter(ho__in=ho).delete()
        NguoiDung.objects.filter(ho_kinh_doanh__in=ho).delete()
        ho.delete()

    def _ho(self, username, ten, ho_ten, mst, dia_chi, tren_nguong, **kw):
        ho = HoKinhDoanh.objects.create(ten=ten, ho_ten_chu_ho=ho_ten, ma_so_thue=mst, dia_chi_tru_so=dia_chi,
                                        ngay_bat_dau_kinh_doanh=date(2024, 3, 1), **kw)
        *dem, ten_goi = ho_ten.split()
        chu = NguoiDung.objects.create_user(username, password=MAT_KHAU, vai_tro="CHU_HO", ho_kinh_doanh=ho,
                                            last_name=" ".join(dem), first_name=ten_goi)
        PhuongPhapNam.objects.create(ho=ho, nam=2026, phuong_phap="TY_LE_DOANH_THU", tren_nguong_tu_dau_nam=tren_nguong, nguoi_chon=chu)
        return ho, chu

    def _ban(self, ho, chu, quy, tong_trieu, so_gd, nganh, dia_diem, dien_giai, kenh=KENH.TRUC_TIEP, khau_tru=(0, 0)):
        """Rải `tong_trieu` triệu đồng thành `so_gd` giao dịch trong quý; tổng khớp tuyệt đối."""
        dau, cuoi = dau_quy(2026, quy), min(cuoi_quy(2026, quy), self.hom_nay)
        if cuoi < dau:
            return
        trong_so = [self.rd.uniform(0.7, 1.3) for _ in range(so_gd)]
        nghin = tong_trieu * 1000
        phan = [int(nghin * t / sum(trong_so)) for t in trong_so]
        phan[-1] += nghin - sum(phan)
        for i, p in enumerate(phan):
            self.so_hd += 1
            tien = p * 1000
            GiaoDich.objects.create(
                ho=ho, ngay_phat_sinh=dau + timedelta(days=i * (cuoi - dau).days // max(so_gd - 1, 1)), so_tien=tien,
                nganh=nganh, dia_diem=dia_diem, kenh_ban=kenh, ky_hieu_hoa_don="2C26MDM", so_hoa_don=str(self.so_hd),
                dien_giai=dien_giai, thue_gtgt_san_khau_tru=round(tien * khau_tru[0]),
                thue_tncn_san_khau_tru=round(tien * khau_tru[1]), nguoi_tao=chu)

    def _chot(self, ho, chu, quy, nop):
        if cuoi_quy(2026, quy) >= timezone.localdate():
            return
        kq = tinh_va_luu(ho, 2026, quy, chu)
        chot_ky(kq.ky, chu)
        for c in kq.chi_tiet.all() if nop else ():
            for sac, tien in (("GTGT", c.thue_gtgt), ("TNCN", c.thue_tncn)):
                if tien:
                    NopThue.objects.create(ho=ho, ky=kq.ky, sac_thue=sac, dia_diem=c.dia_diem, so_tien=tien, nguoi_tao=chu,
                                           ngay_nop=han_nop_quy(2026, quy) - timedelta(days=5), so_chung_tu=f"DEMO-Q{quy}-{sac}-{c.pk}")

    def _tap_hoa(self):
        self.so_hd = 0
        ho, chu = self._ho("demo_taphoa", "Tạp hóa Minh An (demo)", "Nguyễn Minh An", MST[0], "Số 1 phố Demo, Hà Nội", True,
                           ngay_dang_ky_hddt=date(2026, 1, 10))
        nganh = NganhNgheHo.objects.create(ho=ho, ten_nganh="Bán lẻ tạp hóa", thuoc_dien_giam_gtgt=True,
                                           nhom_nganh=NhomNganh.objects.get(ma="PHAN_PHOI"))
        dd = DiaDiem.objects.create(ho=ho, ten="Cửa hàng chính", dia_chi="Số 1 phố Demo, Hà Nội", la_tru_so=True)
        for quy, trieu in enumerate((500, 600, 650, 650), 1):
            self._ban(ho, chu, quy, trieu, 40, nganh, dd, "Bán hàng trong ngày")
        for quy in range(1, 4):
            self._chot(ho, chu, quy, nop=quy < 3)  # quý 3 để lại công nợ cho phần demo nộp thuế
        canh_bao_vuot_nguong(ho, 2026)

    def _quan_an(self):
        self.so_hd = 0
        ho, chu = self._ho("demo_quanan", "Quán ăn Hương Quê (demo)", "Trần Thu Hương", MST[1], "Số 2 phố Demo, Hà Nội", False)
        an = NganhNgheHo.objects.create(ho=ho, ten_nganh="Phục vụ ăn uống", thuoc_dien_giam_gtgt=True,
                                        nhom_nganh=NhomNganh.objects.get(ma="SAN_XUAT"))
        uong = NganhNgheHo.objects.create(ho=ho, ten_nganh="Bán đồ uống đóng chai", thuoc_dien_giam_gtgt=True,
                                          nhom_nganh=NhomNganh.objects.get(ma="PHAN_PHOI"))
        d1 = DiaDiem.objects.create(ho=ho, ten="Cơ sở chính", dia_chi="Số 2 phố Demo, Hà Nội", la_tru_so=True)
        d2 = DiaDiem.objects.create(ho=ho, ten="Chi nhánh 2", dia_chi="Số 3 phố Demo, Hà Nội", ma_dia_diem="CN2")
        ghi = NguoiDung.objects.create_user("demo_ghiso", password=MAT_KHAU, vai_tro="NGUOI_GHI_SO", ho_kinh_doanh=ho,
                                            last_name="Lê Văn", first_name="Bình")
        ghi.dia_diem_duoc_phep.set([d2])
        for quy, (a1, a2, u1, san) in enumerate(((180, 90, 60, 40), (200, 100, 70, 50), (230, 120, 80, 60), (220, 120, 80, 60)), 1):
            self._ban(ho, chu, quy, a1, 25, an, d1, "Doanh thu ăn uống tại chỗ")
            self._ban(ho, ghi, quy, a2, 20, an, d2, "Doanh thu ăn uống tại chỗ")
            self._ban(ho, chu, quy, u1, 15, uong, d1, "Bán đồ uống đóng chai")
            self._ban(ho, chu, quy, san, 12, an, d1, "Đơn hàng qua sàn", KENH.SAN_TMDT, (0.03, 0.015))
        for quy in (1, 2, 3):
            self._chot(ho, chu, quy, nop=quy == 3)
        canh_bao_vuot_nguong(ho, 2026)
