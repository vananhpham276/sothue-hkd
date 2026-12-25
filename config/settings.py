"""Cấu hình Django cho hệ thống quản lý doanh thu và nghĩa vụ thuế hộ kinh doanh Nhóm 2."""
import os
from pathlib import Path

from django.contrib.messages import constants as message_constants

BASE_DIR = Path(__file__).resolve().parent.parent

# Khi triển khai: đặt biến môi trường DJANGO_SECRET_KEY, DJANGO_DEBUG=0, DJANGO_ALLOWED_HOSTS.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-only-khong-dung-khi-trien-khai-doi-khoa-nay"
)
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # Ứng dụng của đề tài
    "accounts",   # Người dùng, vai trò, phân quyền (FR01–FR03)
    "hokd",       # Hồ sơ hộ, ngành nghề, địa điểm, phương pháp TNCN (FR04–FR05)
    "thamso",     # Tham số thuế có thời gian hiệu lực (FR16, NFR02)
    "doanhthu",   # Ghi nhận doanh thu (FR06–FR07)
    "thue",       # Kỳ thuế, kết quả tính thuế, nộp thuế (FR08–FR12)
    "nhatky",     # Nhật ký thao tác, thông báo (FR14, FR17)
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "accounts.context_processors.ho_hien_tai",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# SQLite khi phát triển; đặt POSTGRES_DB (và các biến đi kèm) để dùng PostgreSQL khi triển khai.
if os.environ.get("POSTGRES_DB"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["POSTGRES_DB"],
            "USER": os.environ.get("POSTGRES_USER", "postgres"),
            "PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
            "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
            "PORT": os.environ.get("POSTGRES_PORT", "5432"),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

AUTH_USER_MODEL = "accounts.NguoiDung"

# NFR03: mật khẩu được băm (mặc định PBKDF2 của Django) và kiểm tra độ mạnh.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# NFR03: phiên tự hết hạn sau 30 phút không thao tác.
SESSION_COOKIE_AGE = 30 * 60
SESSION_SAVE_EVERY_REQUEST = True

LOGIN_URL = "dang-nhap"
LOGIN_REDIRECT_URL = "trang-chu"
LOGOUT_REDIRECT_URL = "dang-nhap"

LANGUAGE_CODE = "vi"
TIME_ZONE = "Asia/Ho_Chi_Minh"
USE_I18N = True
USE_TZ = True
# Tắt để năm và mã bản ghi không bị in thành "2.026"; số tiền dùng bộ lọc |tien.
USE_THOUSAND_SEPARATOR = False

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Ánh xạ mức thông báo sang lớp màu của Bootstrap 5.
MESSAGE_TAGS = {message_constants.ERROR: "danger"}
