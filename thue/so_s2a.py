"""UC11: lập Sổ doanh thu bán hàng hóa, dịch vụ (Mẫu S2a-HKD) và xuất Excel."""
from dataclasses import dataclass, field
from datetime import date
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side

from .lich import cuoi_quy, dau_quy
from .models import KyThue
from .services import ket_qua_hien_hanh


@dataclass
class NhomSo:
    ten: str
    dong: list = field(default_factory=list)
    tong: int = 0
    gtgt: object = None
    tncn: object = None


@dataclass
class So:
    ho: object
    dia_diem: object
    ten_ky: str
    trang_thai: str
    nhom: list
    tong: int
    tong_gtgt: object
    tong_tncn: object
    ghi_chu: str = ""


def khoang_ky(nam: int, loai: str, so: int):
    """(ngày đầu, ngày cuối, tên kỳ) của kỳ 'thang', 'quy' hoặc 'nam'."""
    if loai == "thang":
        cuoi = cuoi_quy(nam, (so - 1) // 3 + 1) if so % 3 == 0 else date(nam, so + 1, 1) - (date(2000, 1, 2) - date(2000, 1, 1))
        return date(nam, so, 1), cuoi, f"Tháng {so}/{nam}"
    if loai == "quy":
        return dau_quy(nam, so), cuoi_quy(nam, so), f"Quý {so}/{nam}"
    return date(nam, 1, 1), date(nam, 12, 31), f"Năm {nam}"


def lap_so(ho, dia_diem, nam: int, loai: str, so: int) -> So:
    dau, cuoi, ten = khoang_ky(nam, loai, so)
    gd = (
        ho.giao_dich.filter(da_huy=False, dia_diem=dia_diem, ngay_phat_sinh__range=(dau, cuoi))
        .select_related("nganh__nhom_nganh")
        .order_by("nganh__nhom_nganh__thu_tu", "nganh_id", "ngay_phat_sinh", "id")
    )
    nhom = {}
    for g in gd:
        n = nhom.setdefault(g.nganh_id, NhomSo(g.nganh.ten_nganh))
        n.dong.append(g)
        n.tong += g.so_tien

    trang_thai, ghi_chu, co_thue = "", "", False
    if loai == "quy":  # thuế chỉ xác định theo quý
        ky = KyThue.objects.filter(ho=ho, nam=nam, quy=so).first()
        kq = ket_qua_hien_hanh(ky) if ky else None
        trang_thai = ky.get_trang_thai_display() if ky else "Chưa tính thuế"
        if kq:
            co_thue = True
            for n in nhom.values():
                n.gtgt = n.tncn = 0
            for c in kq.chi_tiet.filter(dia_diem=dia_diem).select_related("nganh"):
                n = nhom.setdefault(c.nganh_id, NhomSo(c.nganh.ten_nganh, gtgt=0, tncn=0))
                n.gtgt += c.thue_gtgt
                n.tncn += c.thue_tncn
            if kq.co_nghia_vu and kq.tinh_tu_ngay and kq.tinh_tu_ngay < dau:
                ghi_chu = "Số thuế được tính trên doanh thu lũy kế từ đầu năm vì đây là quý đầu tiên vượt 01 tỷ đồng."
    ds = list(nhom.values())
    return So(
        ho, dia_diem, ten, trang_thai, ds, sum(n.tong for n in ds),
        sum(n.gtgt for n in ds) if co_thue else None, sum(n.tncn for n in ds) if co_thue else None, ghi_chu,
    )


def _an_toan(s):
    """Chuỗi bắt đầu bằng ký tự công thức sẽ bị Excel thực thi; thêm dấu nháy để vô hiệu."""
    s = str(s or "")
    return "'" + s if s[:1] in ("=", "+", "-", "@") else s


def xuat_excel(so: So) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "S2a-HKD"
    dam, giua = Font(bold=True), Alignment(horizontal="center", vertical="center", wrap_text=True)
    vien = Border(*[Side(style="thin")] * 4)
    for c, w in zip("ABCD", (16, 14, 50, 20)):
        ws.column_dimensions[c].width = w
    for dong in (f"HỘ, CÁ NHÂN KINH DOANH: {so.ho.ten}", f"Địa chỉ: {so.ho.dia_chi_tru_so}", f"Mã số thuế: {so.ho.ma_so_thue}"):
        ws.append([_an_toan(dong)])
    ws["D1"], ws["D1"].font, ws["D1"].alignment = "Mẫu số S2a-HKD", dam, giua
    ws.append([])
    for dong, f in (("SỔ DOANH THU BÁN HÀNG HÓA, DỊCH VỤ", Font(bold=True, size=14)),
                    (f"Địa điểm kinh doanh: {so.dia_diem.ten} – {so.dia_diem.dia_chi}", None),
                    (f"Kỳ kê khai: {so.ten_ky}" + (f" ({so.trang_thai})" if so.trang_thai else ""), None)):
        ws.append([dong])
        ws.merge_cells(start_row=ws.max_row, end_row=ws.max_row, start_column=1, end_column=4)
        ws.cell(ws.max_row, 1).alignment = giua
        if f:
            ws.cell(ws.max_row, 1).font = f
    ws.append(["Đơn vị tính: đồng"])
    dau_bang = ws.max_row + 1
    ws.append(["Số hiệu chứng từ", "Ngày, tháng", "Diễn giải", "Số tiền"])
    ws.append(["A", "B", "C", "1"])
    for r in (dau_bang, dau_bang + 1):
        for c in range(1, 5):
            ws.cell(r, c).font, ws.cell(r, c).alignment = dam, giua

    def tong(ten, tien):
        ws.append(["", "", ten, None if tien is None else int(tien)])
        ws.cell(ws.max_row, 3).font = ws.cell(ws.max_row, 4).font = dam

    for i, n in enumerate(so.nhom, 1):
        tong(_an_toan(f"{i}. {n.ten}"), None)
        for g in n.dong:
            ws.append([_an_toan(f"{g.ky_hieu_hoa_don} {g.so_hoa_don}".strip()), g.ngay_phat_sinh,
                       _an_toan(g.dien_giai or g.get_kenh_ban_display()), int(g.so_tien)])
        tong(f"Tổng cộng ({i})", n.tong)
        if n.gtgt is not None:
            tong("Thuế GTGT phải nộp", n.gtgt)
            tong("Thuế TNCN phải nộp", n.tncn)
    tong("TỔNG DOANH THU", so.tong)
    if so.tong_gtgt is not None:
        tong("TỔNG SỐ THUẾ GTGT PHẢI NỘP", so.tong_gtgt)
        tong("TỔNG SỐ THUẾ TNCN PHẢI NỘP", so.tong_tncn)
    for hang in ws.iter_rows(min_row=dau_bang, max_row=ws.max_row, max_col=4):
        for o in hang:
            o.border = vien
        hang[1].number_format = "dd/mm/yyyy"
        hang[2].alignment = Alignment(wrap_text=True)
        if hang[3].row > dau_bang + 1:
            hang[3].number_format = "#,##0"
    if so.ghi_chu:
        ws.append([])
        ws.append([f"Ghi chú: {so.ghi_chu}"])
    ws.append([])
    ws.append(["", "", "", "Ngày ... tháng ... năm ..."])
    ws.append(["", "", "", "NGƯỜI ĐẠI DIỆN HỘ KINH DOANH"])
    ws.cell(ws.max_row, 4).font, ws.cell(ws.max_row, 4).alignment = dam, giua
    ws.page_setup.paperSize, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 9, 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    bo = BytesIO()
    wb.save(bo)
    return bo.getvalue()
