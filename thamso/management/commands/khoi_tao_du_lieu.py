"""Nạp dữ liệu danh mục: nhóm ngành (Bảng A.2), tham số thuế (Bảng A.5), ngày nghỉ lễ cố định.

Chạy lại nhiều lần vẫn an toàn (không tạo trùng).
    python manage.py khoi_tao_du_lieu
"""
from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from hokd.models import NhomNganh
from thamso.models import NgayNghi, PhienBanThamSo, ThamSo

ND68 = "NĐ 68/2026/NĐ-CP"
ND141 = "sửa đổi bởi khoản 1 Điều 1 NĐ 141/2026/NĐ-CP"
LUAT_TNCN = "Luật Thuế TNCN số 109/2025/QH15"
LUAT_GTGT_TT69 = "Điểm b khoản 2 Điều 12 Luật Thuế GTGT số 48/2024/QH15; Phụ lục I Thông tư 69/2025/TT-BTC"
D_GTGT = date(2025, 7, 1)
D_2026 = date(2026, 1, 1)
D_ND68 = date(2026, 3, 5)

NHOM_NGANH = [
    # (mã, tỷ lệ GTGT, thuế suất TNCN phương pháp 1)
    ("PHAN_PHOI", "0.01", "0.005"),
    ("DICH_VU", "0.05", "0.02"),
    ("SAN_XUAT", "0.03", "0.015"),
    ("NOI_DUNG_SO", "0.05", "0.05"),
    ("KHAC", "0.02", "0.01"),
]

# (mã, tên, kiểu, giá trị, hiệu lực từ, hiệu lực đến, căn cứ, là tham số pháp lý)
THAM_SO = [
    ("NGUONG_KHONG_CHIU_THUE", "Ngưỡng doanh thu năm không chịu thuế GTGT, TNCN", "TIEN", "1000000000",
     D_2026, None, f"Điều 3, Điều 4 {ND68}, {ND141}", True),
    ("NGUONG_TREN_NHOM_2", "Ngưỡng doanh thu năm tối đa của Nhóm 2", "TIEN", "3000000000",
     D_2026, None, f"Khoản 3 Điều 7 {LUAT_TNCN}", True),
    ("MUC_TRU_TNCN_NAM", "Mức trừ khi tính thuế TNCN theo phương pháp 1 (mỗi năm)", "TIEN", "1000000000",
     D_2026, None, f"Điểm a khoản 3 Điều 7 {LUAT_TNCN}; khoản 3 Điều 4 {ND68} (sửa đổi bởi NĐ 141/2026/NĐ-CP)", True),
    ("HE_SO_GIAM_GTGT", "Hệ số giảm tỷ lệ % GTGT (giảm 20%)", "HE_SO", "0.8",
     D_GTGT, date(2026, 12, 31), "Nghị quyết 204/2025/QH15; khoản 2 Điều 1 NĐ 174/2025/NĐ-CP", True),
    ("THUE_SUAT_TNCN_THU_NHAP", "Thuế suất TNCN theo thu nhập tính thuế (phương pháp 2)", "TY_LE", "0.15",
     D_2026, None, f"Khoản 2 Điều 7 {LUAT_TNCN}", True),
    ("HAN_NOP_QUY", "Hạn nộp hồ sơ quý: ngày cuối cùng của tháng thứ N kể từ hết quý", "SO_THANG", "1",
     D_ND68, None, f"Điểm a khoản 3 Điều 8 {ND68}", True),
    ("NGUONG_TT_KHONG_TIEN_MAT", "Ngưỡng thanh toán phải có chứng từ không dùng tiền mặt", "TIEN", "5000000",
     D_ND68, None, f"Khoản 1 Điều 6 {ND68}", True),
    ("THOI_HAN_DANG_KY_HDDT", "Thời hạn đăng ký hóa đơn điện tử kể từ hết kỳ vượt ngưỡng", "SO_NGAY", "30",
     D_2026, None, f"Điểm c khoản 5 Điều 8 {ND68} (sửa đổi bởi khoản 2 Điều 1 NĐ 141/2026/NĐ-CP)", True),
    ("THOI_HAN_LUU_TRU_NAM", "Thời hạn lưu trữ tài liệu kế toán tối thiểu", "SO_NAM", "5",
     D_2026, None, "Điều 3 Thông tư 152/2025/TT-BTC", True),
    ("NHAC_TRUOC_HAN_NGAY", "Số ngày nhắc trước hạn nộp", "SO_NGAY", "7",
     D_2026, None, "Tham số vận hành của hệ thống (không phải quy định pháp luật)", False),
]
for ma, gtgt, tncn in NHOM_NGANH:
    ten = NhomNganh.Ma(ma).label
    THAM_SO.append((f"TY_LE_GTGT_{ma}", f"Tỷ lệ % GTGT – {ten}", "TY_LE", gtgt, D_GTGT, None, LUAT_GTGT_TT69, True))
    THAM_SO.append((f"THUE_SUAT_TNCN_{ma}", f"Thuế suất TNCN trên doanh thu – {ten}", "TY_LE", tncn, D_2026, None,
                    f"Điểm b đến điểm e khoản 3 Điều 7 {LUAT_TNCN}", True))

NGAY_NGHI_CO_DINH = [((1, 1), "Tết Dương lịch"), ((4, 30), "Ngày Chiến thắng"),
                     ((5, 1), "Ngày Quốc tế Lao động"), ((9, 2), "Quốc khánh")]


class Command(BaseCommand):
    help = "Nạp nhóm ngành, tham số thuế (Bảng A.5) và ngày nghỉ lễ cố định."

    @transaction.atomic
    def handle(self, *args, **options):
        for thu_tu, (ma, _, _) in enumerate(NHOM_NGANH, start=1):
            NhomNganh.objects.update_or_create(
                ma=ma, defaults={"ten": NhomNganh.Ma(ma).label, "thu_tu": thu_tu}
            )

        so_moi = 0
        for ma, ten, kieu, gia_tri, tu, den, can_cu, phap_ly in THAM_SO:
            ts, _ = ThamSo.objects.update_or_create(
                ma=ma, defaults={"ten": ten, "kieu": kieu, "la_tham_so_phap_ly": phap_ly}
            )
            _, moi = PhienBanThamSo.objects.get_or_create(
                tham_so=ts, hieu_luc_tu=tu,
                defaults={"gia_tri": Decimal(gia_tri), "hieu_luc_den": den, "can_cu": can_cu},
            )
            so_moi += moi

        for nam in (2026, 2027):
            for (thang, ngay), ten in NGAY_NGHI_CO_DINH:
                NgayNghi.objects.get_or_create(ngay=date(nam, thang, ngay), defaults={"ten": ten})

        self.stdout.write(self.style.SUCCESS(
            f"Đã nạp {NhomNganh.objects.count()} nhóm ngành, {ThamSo.objects.count()} tham số "
            f"({so_moi} phiên bản mới), {NgayNghi.objects.count()} ngày nghỉ. "
            "Lưu ý: bổ sung ngày nghỉ Tết Nguyên đán, Giỗ Tổ và ngày nghỉ bù trong trang quản trị."
        ))
