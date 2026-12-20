from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
# Render exposes the public hostname of the service in this variable.
if render_hostname := env("RENDER_EXTERNAL_HOSTNAME", default=""):
    ALLOWED_HOSTS.append(render_hostname)
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# Production behind a TLS-terminating proxy (Render): HTTPS redirect, secure cookies.
HTTPS_ONLY = env.bool("HTTPS_ONLY", default=False)
if HTTPS_ONLY:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_REDIRECT_EXEMPT = [r"^health/$"]  # the platform health check may use plain HTTP
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=0)


# Application definition

INSTALLED_APPS = [
    "unfold",  # the admin theme; must come before django.contrib.admin
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "drf_spectacular",
    "teams",
    "standings",
    "matches",
    "players",
    "visitors",
    "poll",
]

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Football API",
    "DESCRIPTION": "API for the football team website: teams, matches, standings and players.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.gzip.GZipMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "config.cache.PublicApiCacheMiddleware",
    "config.noindex.NoIndexMiddleware",
    "visitors.middleware.VisitLogMiddleware",
]

# The /api/ is public and read-only (no cookies, no credentials), so any site may read it. That also
# keeps the CDN cache safe: the response does not depend on which site asked.
# /media/ (only served by Django in development; production images come from Cloudinary) is
# public too, so the site can draw the team logos and photos on a canvas for the shared pictures.
CORS_URLS_REGEX = r"^/(api|media)/.*$"
CORS_ALLOW_ALL_ORIGINS = env.bool("CORS_ALLOW_ALL_ORIGINS", default=True)
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
# For example https://.*\.pages\.dev to also allow preview deployments of the frontend.
CORS_ALLOWED_ORIGIN_REGEXES = env.list("CORS_ALLOWED_ORIGIN_REGEXES", default=[])

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {"default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}

# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = "uk"

TIME_ZONE = "Europe/Kyiv"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"  # collectstatic target, served by WhiteNoise

# User-uploaded files (team logos, player photos)
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    # With CLOUDINARY_URL set, uploads go to Cloudinary (the platform disk is ephemeral);
    # otherwise they are stored in MEDIA_ROOT (local development).
    "default": {
        "BACKEND": (
            "cloudinary_storage.storage.MediaCloudinaryStorage"
            if env("CLOUDINARY_URL", default="")
            else "django.core.files.storage.FileSystemStorage"
        )
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if not DEBUG
        else "django.contrib.staticfiles.storage.StaticFilesStorage"
    },
}
WHITENOISE_MANIFEST_STRICT = False  # a missing manifest entry must not break a page


# Email
# https://docs.djangoproject.com/en/6.1/topics/email/#topic-email-configuration

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}

# How long a CDN may cache the public API (seconds). 0 turns the cache headers off.
API_CACHE_SECONDS = env.int("API_CACHE_SECONDS", default=60)

# Admin theme (https://unfoldadmin.com): the club red, sidebar with search.
UNFOLD = {
    "SITE_TITLE": "Черкаси ФАМ",
    "SITE_HEADER": "Черкаси ФАМ",
    "SITE_SYMBOL": "sports_soccer",
    "SHOW_HISTORY": True,
    "SHOW_VIEW_ON_SITE": False,
    "COLORS": {
        "primary": {
            "50": "254 242 242",
            "100": "254 226 226",
            "200": "254 202 202",
            "300": "252 165 165",
            "400": "248 113 113",
            "500": "239 68 68",
            "600": "220 38 38",
            "700": "185 28 28",
            "800": "153 27 27",
            "900": "127 29 29",
            "950": "69 10 10",
        },
    },
    "SIDEBAR": {"show_search": True, "show_all_applications": True},
}

# After signing in the admin theme sends people to "/accounts/profile/" unless told otherwise.
LOGIN_REDIRECT_URL = "/admin/"


# The site's pages are built from the data: after an edit its hosting is asked for a new build.
SITE_DEPLOY_HOOK_URL = env("SITE_DEPLOY_HOOK_URL", default="")
SITE_DEPLOY_DELAY_SECONDS = env.int("SITE_DEPLOY_DELAY_SECONDS", default=180)

# Visitor log: IP + approximate location (MaxMind GeoLite2-City, see `manage.py update_geoip`).
VISIT_LOG_ENABLED = env.bool("VISIT_LOG_ENABLED", default=True)
VISIT_LOG_RETENTION_DAYS = env.int("VISIT_LOG_RETENTION_DAYS", default=90)
# Hourly limits against floods (see visitors/limits.py); 0 switches a limit off.
VISIT_PING_LIMIT_PER_IP = env.int("VISIT_PING_LIMIT_PER_IP", default=30)
VISIT_PING_LIMIT_TOTAL = env.int("VISIT_PING_LIMIT_TOTAL", default=600)
VISIT_LOG_LIMIT_PER_IP = env.int("VISIT_LOG_LIMIT_PER_IP", default=600)
VISIT_LOG_LIMIT_TOTAL = env.int("VISIT_LOG_LIMIT_TOTAL", default=5000)
# Poll "which team do you support": one vote per person is enforced in poll/services.py.
POLL_MAX_VOTES_PER_IP = env.int("POLL_MAX_VOTES_PER_IP", default=3)  # shared Wi-Fi; 0 = no cap
POLL_LIMIT_PER_IP = env.int("POLL_LIMIT_PER_IP", default=30)  # attempts per hour
POLL_LIMIT_TOTAL = env.int("POLL_LIMIT_TOTAL", default=600)
# Asking "did I vote?" happens on every visit of the home page, so it has its own, wider limit.
POLL_STATUS_LIMIT_PER_IP = env.int("POLL_STATUS_LIMIT_PER_IP", default=200)
POLL_STATUS_LIMIT_TOTAL = env.int("POLL_STATUS_LIMIT_TOTAL", default=5000)
GEOIP_DB_PATH = Path(env("GEOIP_DB_PATH", default=str(BASE_DIR / "geoip" / "GeoLite2-City.mmdb")))
MAXMIND_ACCOUNT_ID = env("MAXMIND_ACCOUNT_ID", default="")
MAXMIND_LICENSE_KEY = env("MAXMIND_LICENSE_KEY", default="")
