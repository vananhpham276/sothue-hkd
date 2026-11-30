from django.forms.models import model_to_dict

from .models import NhatKy, ThongBao


def anh_chup(obj):
    """Ảnh chụp các trường của một bản ghi để lưu vào gia_tri_cu / gia_tri_moi."""
    return model_to_dict(obj) if obj is not None else None


def ghi_nhat_ky(nguoi_dung, hanh_dong, doi_tuong, *, gia_tri_cu=None, gia_tri_moi=None, ghi_chu="", ho=None):
    """Ghi một dòng nhật ký. `doi_tuong` là bản ghi Django hoặc chuỗi mô tả."""
    if hasattr(doi_tuong, "_meta"):
        ten = doi_tuong._meta.label
        ma = str(doi_tuong.pk or "")
        if ho is None:
            ho = getattr(doi_tuong, "ho", None)
    else:
        ten, ma = str(doi_tuong), ""
    return NhatKy.objects.create(
        ho=ho,
        nguoi_dung=nguoi_dung if getattr(nguoi_dung, "is_authenticated", False) else None,
        hanh_dong=hanh_dong,
        doi_tuong=ten,
        doi_tuong_id=ma,
        gia_tri_cu=gia_tri_cu,
        gia_tri_moi=gia_tri_moi,
        ghi_chu=ghi_chu,
    )


def tao_thong_bao(ho, loai, khoa, tieu_de, noi_dung, han=None):
    """Tạo thông báo nếu chưa có thông báo cùng khóa. Trả về (thông báo, mới_tạo)."""
    return ThongBao.objects.get_or_create(
        ho=ho, khoa=khoa, defaults={"loai": loai, "tieu_de": tieu_de, "noi_dung": noi_dung, "han": han}
    )
