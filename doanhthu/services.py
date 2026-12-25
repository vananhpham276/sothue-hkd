"""UC09: cảnh báo khi doanh thu lũy kế năm lần đầu vượt 01 tỷ hoặc 03 tỷ (R03, R04, R23)."""
from datetime import date

from nhatky.models import ThongBao
from nhatky.services import tao_thong_bao
from thamso.services import ThieuThamSo, lay_gia_tri
from thue.lich import cuoi_quy, han_dang_ky_hddt
from thue.services import doanh_thu_luy_ke


def quy_vuot_nguong(ho, nam, nguong):
    """Quý đầu tiên có doanh thu lũy kế vượt `nguong`, hoặc None."""
    for q in range(1, 5):
        if doanh_thu_luy_ke(ho, date(nam, 1, 1), cuoi_quy(nam, q)) > nguong:
            return q
    return None


def canh_bao_vuot_nguong(ho, nam: int):
    """Tạo cảnh báo nếu vừa vượt ngưỡng. Trả về danh sách thông báo mới tạo."""
    cuoi = date(nam, 12, 31)
    try:
        n1, n3 = lay_gia_tri("NGUONG_KHONG_CHIU_THUE", cuoi), lay_gia_tri("NGUONG_TREN_NHOM_2", cuoi)
    except ThieuThamSo:
        return []
    luy_ke = doanh_thu_luy_ke(ho, date(nam, 1, 1), cuoi)
    moi = []
    if luy_ke > n1:
        q = quy_vuot_nguong(ho, nam, n1)
        nd = f"Doanh thu lũy kế năm {nam} đã vượt 01 tỷ đồng trong quý {q}. Hộ phải khai, nộp thuế GTGT và TNCN từ quý này (R03)."
        han = None
        if not ho.ngay_dang_ky_hddt:
            han = han_dang_ky_hddt(nam, q)
            nd += f" Hộ chưa ghi nhận đăng ký hóa đơn điện tử: hạn đăng ký {han:%d/%m/%Y} (R23)."
        moi.append(tao_thong_bao(ho, ThongBao.Loai.VUOT_1_TY, f"VUOT_1_TY-{nam}", f"Doanh thu năm {nam} vượt 01 tỷ đồng", nd, han))
    if luy_ke > n3:
        moi.append(tao_thong_bao(
            ho, ThongBao.Loai.VUOT_3_TY, f"VUOT_3_TY-{nam}", f"Doanh thu năm {nam} vượt 03 tỷ đồng",
            f"Doanh thu lũy kế năm {nam} đã vượt 03 tỷ đồng. Từ năm {nam + 1} hộ bắt buộc chuyển sang phương pháp "
            "thu nhập tính thuế × thuế suất (R04)."))
    return [tb for tb, la_moi in moi if la_moi]
