import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PRODUCTION = os.environ.get("MUNICIPAL_ENV") == "production"
SECRET_KEY = os.environ.get("MUNICIPAL_SECRET_KEY", "")
if not SECRET_KEY:
    if PRODUCTION:
        raise RuntimeError("MUNICIPAL_SECRET_KEY is required")
    SECRET_KEY = "local-development-only-never-use-in-production-8d29f0d3"
DEBUG = not PRODUCTION
ALLOWED_HOSTS = ["*"] if PRODUCTION else ["localhost", "127.0.0.1", "testserver"]
MUNICIPAL_ADMIN_HOST = os.environ.get("MUNICIPAL_ADMIN_HOST", "admin.communekafountine.sn")
CSRF_TRUSTED_ORIGINS = [v for v in os.environ.get("MUNICIPAL_CSRF_ORIGINS", "").split(",") if v]
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "django.contrib.postgres",
    "django_otp", "django_otp.plugins.otp_totp", "portal",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "portal.security.RequestLimitsMiddleware",
    "portal.security.PublicHostMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "municipal.urls"
WSGI_APPLICATION = "municipal.wsgi.application"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [BASE_DIR / "portal" / "templates"],
    "APP_DIRS": True, "OPTIONS": {"context_processors": [
        "django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
if os.environ.get("PGHOST"):
    DATABASES = {"default": {"ENGINE": "django.db.backends.postgresql",
        "HOST": os.environ["PGHOST"], "PORT": os.environ.get("PGPORT", "5432"),
        "NAME": os.environ["PGDATABASE"], "USER": os.environ["PGUSER"],
        "PASSWORD": os.environ["PGPASSWORD"], "CONN_MAX_AGE": 60}}
elif PRODUCTION:
    raise RuntimeError("PostgreSQL configuration is required in production")
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "municipal.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Dakar"
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = Path(os.environ.get("MUNICIPAL_MEDIA_ROOT", BASE_DIR / "media"))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LOGIN_URL = "/citoyen/connexion/"
MUNICIPAL_SLUG = os.environ.get("MUNICIPAL_SLUG", "kafountine")
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if PRODUCTION else None
SECURE_SSL_REDIRECT = PRODUCTION
SESSION_COOKIE_SECURE = PRODUCTION
CSRF_COOKIE_SECURE = PRODUCTION
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000 if PRODUCTION else 0
SECURE_REFERRER_POLICY = "same-origin"
SESSION_COOKIE_AGE = 3600
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
OTP_TOTP_ISSUER = "Commune de Kafountine"
OTP_TOTP_THROTTLE_FACTOR = 1
EMAIL_BACKEND = ("django.core.mail.backends.smtp.EmailBackend" if PRODUCTION
                 else "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = os.environ.get("MUNICIPAL_EMAIL_HOST", "")
EMAIL_PORT = int(os.environ.get("MUNICIPAL_EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.environ.get("MUNICIPAL_EMAIL_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("MUNICIPAL_EMAIL_PASSWORD", "")
EMAIL_USE_TLS = PRODUCTION
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.environ.get("MUNICIPAL_FROM_EMAIL", "noreply@localhost")
PUBLIC_BASE_URL = os.environ.get("MUNICIPAL_PUBLIC_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
CITIZEN_REGISTRATION_ENABLED = os.environ.get("MUNICIPAL_CITIZEN_REGISTRATION_ENABLED") == "true"
if PRODUCTION and CITIZEN_REGISTRATION_ENABLED and (not EMAIL_HOST or not EMAIL_HOST_USER
    or not os.environ.get("MUNICIPAL_EMAIL_PASSWORD") or not PUBLIC_BASE_URL.startswith("https://")
    or DEFAULT_FROM_EMAIL == "noreply@localhost"):
    raise RuntimeError("Configuration SMTP, expéditeur et URL HTTPS requis pour les inscriptions")
LOGGING = {
    "version": 1, "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"municipal.security": {"handlers": ["console"], "level": "WARNING", "propagate": False}},
}
DATA_UPLOAD_MAX_MEMORY_SIZE = 65536
FILE_UPLOAD_MAX_MEMORY_SIZE = 65536
TRUSTED_PROXY_CIDRS = [v for v in os.environ.get("MUNICIPAL_TRUSTED_PROXY_CIDRS", "").split(",") if v]
