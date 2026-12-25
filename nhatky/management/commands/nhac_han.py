"""UC17: nhắc hạn nộp tờ khai, nộp thuế quý và đăng ký hóa đơn điện tử.

Đặt lịch chạy hằng ngày (Windows Task Scheduler hoặc cron):
    python manage.py nhac_han
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.utils.dateparse import parse_date

from doanhthu.services import quy_vuot_nguong
from hokd.models import HoKinhDoanh
from nhatky.models import ThongBao
from nhatky.services import tao_thong_bao
from thamso.services import lay_gia_tri
from thue.lich import cuoi_quy, dau_quy, han_dang_ky_hddt, han_nop_quy, quy_cua


def quy_truoc(ngay):
    q = quy_cua(ngay)
    return (ngay.year, q - 1) if q > 1 else (ngay.year - 1, 4)


def nhac_han(hom_nay):
    """Tạo thông báo đến hạn trong N ngày tới (NHAC_TRUOC_HAN_NGAY). Trả về số thông báo mới."""
    so_moi = 0
    bao_truoc = timedelta(days=int(lay_gia_tri("NHAC_TRUOC_HAN_NGAY", hom_nay)))
    nam, quy = quy_truoc(hom_nay)
    if nam < 2026:
        return 0
    nguong = lay_gia_tri("NGUONG_KHONG_CHIU_THUE", cuoi_quy(nam, quy))
    han = han_nop_quy(nam, quy)
    for ho in HoKinhDoanh.objects.exclude(trang_thai=HoKinhDoanh.TrangThai.CHAM_DUT).prefetch_related("dia_diem"):
        q_vuot = quy_vuot_nguong(ho, nam, nguong)
        pp = ho.phuong_phap_nam.filter(nam=nam).first()
        co_nghia_vu = (pp and pp.tren_nguong_tu_dau_nam) or (q_vuot is not None and q_vuot <= quy)
        dd = list(ho.dia_diem.all())
        ngung = bool(dd) and all(d.tam_ngung_tron(dau_quy(nam, quy), cuoi_quy(nam, quy)) for d in dd)
        if co_nghia_vu and not ngung and han - bao_truoc <= hom_nay <= han:
            so_moi += tao_thong_bao(
                ho, ThongBao.Loai.HAN_NOP, f"HAN_NOP-{nam}-Q{quy}", f"Sắp đến hạn khai, nộp thuế quý {quy}/{nam}",
                f"Hạn nộp tờ khai Mẫu 01/CNKD và nộp thuế quý {quy}/{nam} là {han:%d/%m/%Y}.", han)[1]
        if q_vuot and not ho.ngay_dang_ky_hddt:
            han_hd = han_dang_ky_hddt(nam, q_vuot)
            if han_hd - bao_truoc <= hom_nay <= han_hd:
                so_moi += tao_thong_bao(
                    ho, ThongBao.Loai.HAN_HDDT, f"HAN_HDDT-{nam}", "Sắp đến hạn đăng ký hóa đơn điện tử",
                    f"Doanh thu năm {nam} vượt 01 tỷ đồng trong quý {q_vuot}. Hạn đăng ký hóa đơn điện tử là {han_hd:%d/%m/%Y}. "
                    "Sau khi đăng ký, cập nhật ngày đăng ký trong hồ sơ hộ.", han_hd)[1]
    return so_moi


class Command(BaseCommand):
    help = "Tạo thông báo nhắc hạn cho các hộ (chạy hằng ngày)."

    def add_arguments(self, parser):
        parser.add_argument("--ngay", help="Giả lập ngày chạy, dạng YYYY-MM-DD (để kiểm thử).")

    def handle(self, *args, **o):
        ngay = parse_date(o["ngay"]) if o["ngay"] else timezone.localdate()
        self.stdout.write(self.style.SUCCESS(f"{ngay:%d/%m/%Y}: đã tạo {nhac_han(ngay)} thông báo."))
