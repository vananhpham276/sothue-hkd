from django.urls import reverse

# (nhãn, tên url, biểu tượng, các url con cùng làm sáng mục này)
MENU_QUAN_TRI = [("", [
    ("Trang chủ", "trang-chu", "house", ()),
    ("Tài khoản chủ hộ", "chu-ho", "people", ()),
    ("Tham số thuế", "tham-so", "sliders", ("tham-so-chi-tiet",)),
    ("Tra cứu dữ liệu", "admin:index", "database", ()),
])]
TRANG_CHU = ("Trang chủ", "trang-chu", "grid", ())
DOANH_THU = ("Doanh thu", "giao-dich", "cash-stack", ("ghi-doanh-thu", "sua-doanh-thu"))
THUE_QUY = ("Thuế theo quý", "ky-thue", "calculator", ("quy",))
NOP_THUE = ("Nộp thuế", "nop-thue", "credit-card", ())
SO_S2A = ("Sổ S2a", "so-s2a", "journal-text", ())
BAO_CAO = ("Báo cáo", "bao-cao", "bar-chart", ())
MENU_GHI_SO = [("", [TRANG_CHU, DOANH_THU, NOP_THUE, SO_S2A, BAO_CAO])]
MENU_CHU_HO = [
    ("", [TRANG_CHU, DOANH_THU, THUE_QUY, NOP_THUE, SO_S2A, BAO_CAO]),
    ("Quản lý hộ", [
        ("Hồ sơ hộ", "ho-so", "shop", ("ho-sua", "thanh-phan-them", "thanh-phan-sua")),
        ("Phương pháp tính thuế", "phuong-phap", "percent", ()),
        ("Người ghi sổ", "ghi-so", "person-badge", ("ghi-so-sua",)),
        ("Đối chiếu năm", "doi-chieu", "clipboard-check", ()),
        ("Nhật ký thao tác", "nhat-ky", "clock-history", ()),
    ]),
]


def _dung(muc, dang_o):
    nhan, ten, icon, con = muc
    return {"nhan": nhan, "url": reverse(ten), "ten": ten, "icon": icon, "chon": dang_o == ten or dang_o in con}


def ho_hien_tai(request):
    """Đưa menu theo vai trò, hộ kinh doanh và số thông báo chưa đọc vào mọi template."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {}
    khop = getattr(request, "resolver_match", None)
    dang_o = khop.view_name if khop else ""
    ho = getattr(user, "ho_kinh_doanh", None)
    if user.la_quan_tri:
        nhom, duoi = MENU_QUAN_TRI, ()
    elif ho is None:
        nhom, duoi = [("", [TRANG_CHU])], ()
    else:
        nhom = MENU_CHU_HO if user.la_chu_ho else MENU_GHI_SO
        duoi = (TRANG_CHU, DOANH_THU, THUE_QUY if user.la_chu_ho else NOP_THUE)
    ctx = {
        "menu": [{"ten": ten, "muc": [_dung(m, dang_o) for m in ds]} for ten, ds in nhom],
        "menu_duoi": [_dung(m, dang_o) for m in duoi],
    }
    if ho is not None:
        ctx.update(ho_hien_tai=ho, so_thong_bao_chua_doc=ho.thong_bao.filter(da_doc=False).count())
    return ctx
