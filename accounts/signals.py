from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver


@receiver(user_logged_in)
def ghi_dang_nhap(sender, request, user, **kwargs):
    from nhatky.models import NhatKy
    from nhatky.services import ghi_nhat_ky

    ghi_nhat_ky(user, NhatKy.HanhDong.DANG_NHAP, user, ho=user.ho_kinh_doanh, ghi_chu=user.username)
