"""Thuật toán tính thuế theo phương pháp 1 (tỷ lệ % trên doanh thu).

Module thuần Python: không truy vấn CSDL, không ghi cứng ngưỡng hay tỷ lệ; mọi tham số
được truyền vào qua `DongDoanhThu`. Nhờ vậy kiểm thử được độc lập (NFR01).

Quy tắc hiện thực: R09, R10 (GTGT); R11, R12 (TNCN và mức trừ); R20, R21.
Làm tròn: từng dòng (địa điểm × ngành) làm tròn đến đồng, sau đó mới cộng.
"""
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

KHONG = Decimal("0")


def lam_tron(so: Decimal) -> Decimal:
    return Decimal(so).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class DongDoanhThu:
    """Doanh thu của một cặp (địa điểm, ngành nghề) có cùng bộ tỷ lệ."""

    dia_diem_id: int
    nganh_id: int
    ty_le_gtgt: Decimal
    he_so_giam: Decimal
    thue_suat_tncn: Decimal
    doanh_thu: Decimal  # gồm cả doanh thu qua sàn
    doanh_thu_san: Decimal = KHONG  # phần sàn TMĐT đã khấu trừ, khai thay
    gtgt_san: Decimal = KHONG
    tncn_san: Decimal = KHONG


@dataclass(frozen=True)
class DongKetQua:
    dong: DongDoanhThu
    doanh_thu_tu_khai: Decimal
    thue_gtgt: Decimal  # số tự nộp, chỉ tính trên doanh thu tự khai
    muc_tru: Decimal
    doanh_thu_tinh_tncn: Decimal
    tncn_phat_sinh: Decimal
    thue_tncn: Decimal  # số tự nộp sau khi trừ phần sàn đã khấu trừ
    tncn_nop_thua: Decimal


@dataclass
class KetQuaTinh:
    dong: list = field(default_factory=list)
    muc_tru_con_lai: Decimal = KHONG

    def tong(self, ten: str) -> Decimal:
        return sum((getattr(d, ten) for d in self.dong), KHONG)


def phan_bo_muc_tru(cac_dong, muc_tru: Decimal):
    """Phân bổ mức trừ có lợi nhất (Bảng 2.11): ngành có thuế suất TNCN cao được trừ trước.

    Cùng thuế suất thì trừ trước vào dòng ít bị sàn khấu trừ TNCN: tổng thuế phát sinh không đổi,
    nhưng số sàn đã khấu trừ được dùng hết trước khi hộ phải tự nộp.

    Trả về (danh sách [(dòng, mức trừ được phân bổ)], mức trừ còn lại).
    """
    con_lai = max(muc_tru, KHONG)
    ket_qua = []
    for d in sorted(cac_dong, key=lambda d: (-d.thue_suat_tncn, d.tncn_san / (d.doanh_thu or 1), -d.doanh_thu, d.dia_diem_id, d.nganh_id)):
        tru = min(d.doanh_thu, con_lai)
        con_lai -= tru
        ket_qua.append((d, tru))
    return ket_qua, con_lai


def tinh_thue(cac_dong, muc_tru: Decimal) -> KetQuaTinh:
    """Tính thuế GTGT, TNCN cho các dòng doanh thu với mức trừ còn lại `muc_tru`."""
    phan_bo, con_lai = phan_bo_muc_tru(cac_dong, muc_tru)
    kq = KetQuaTinh(muc_tru_con_lai=con_lai)
    for d, tru in phan_bo:
        tu_khai = d.doanh_thu - d.doanh_thu_san
        tinh_tncn = d.doanh_thu - tru
        phat_sinh = lam_tron(tinh_tncn * d.thue_suat_tncn)
        kq.dong.append(
            DongKetQua(
                dong=d,
                doanh_thu_tu_khai=tu_khai,
                thue_gtgt=lam_tron(tu_khai * d.ty_le_gtgt * d.he_so_giam),
                muc_tru=tru,
                doanh_thu_tinh_tncn=tinh_tncn,
                tncn_phat_sinh=phat_sinh,
                thue_tncn=max(phat_sinh - d.tncn_san, KHONG),
                tncn_nop_thua=max(d.tncn_san - phat_sinh, KHONG),
            )
        )
    return kq
