def ho_hien_tai(request):
    """Đưa hộ kinh doanh của người dùng và số thông báo chưa đọc vào mọi template."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated or not getattr(user, "ho_kinh_doanh_id", None):
        return {}
    ho = user.ho_kinh_doanh
    return {"ho_hien_tai": ho, "so_thong_bao_chua_doc": ho.thong_bao.filter(da_doc=False).count()}
