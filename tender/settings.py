from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'django-insecure-n*gi%vaw^x#@r(la-_-iuj2d#*42$$aie)^vju0!k*=&xytvk#'
DEBUG = True
ALLOWED_HOSTS = [
    '.ngrok-free.dev', 
    '.ngrok-free.app',  
    '127.0.0.1', 
    'localhost'
]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'widget_tweaks',
    'crispy_forms',
    'crispy_bootstrap5',

    'tenders.apps.TendersConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'tender.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / "templates"],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'tender.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'dekut_tender_db',
        'USER': 'dekut_user',
        'PASSWORD': 'StrongPassword123!',
        'HOST': 'localhost',
        'PORT': '3306',
        'OPTIONS': {
            'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
        },
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True


STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "tender_list"
LOGOUT_REDIRECT_URL = "index"

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend' 

EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'dekut.tms@gmail.com' 
EMAIL_HOST_PASSWORD = 'yzhm krkp dzoc thyf' 
DEFAULT_FROM_EMAIL = 'DeKUT Tender System <dekut.tms@gmail.com>'

MPESA_CONSUMER_KEY = '3HUFhXVyWN16naKURx1wn3OjC7ewt8igBXxS84BNur93t0Y7'
MPESA_CONSUMER_SECRET = 'xbZVQuvo6OXqKXuEdX4cTA9GyXYoKhR446AGctBzOD4QxS7wgPhkKR0Dsvu0myoP'
MPESA_SHORTCODE = '600000'
MPESA_INITIATOR_NAME = 'testapi'
MPESA_SECURITY_CREDENTIAL = 'I59gXTNr8mKytoRK9aTmyKrFYgRQQ6T0cCY7cUXSppCr83L8tEpVbb8Al9g+VWfOgc6gdpJb+SfK5VmebG+wrVoU7cc3gvYS1dS73xIM+rpfX64rdRFeJO9/rFSq1QlMrXU4vmNwTwfm6gW/wPoTvAgqrYyv2sUmrsBcfUju6z6dbLoqLfyv+iHhDvZWUCEySRsailbSHqrUPftRZgAa78nWAUeGNuy3hFE7W8sX6LxCuQ4clrEdR7VTjZBO0Q06avGc/qcbcrAV4yDjUBlMmHmzQlqCfEkmstLeaA4M2i5jwOWiFLsIgKobc1tKqv4U6Y/YQrp/C7xo6TulrvTgvw=='
MPESA_CALLBACK_BASE = 'https://unfocussing-governmentally-simonne.ngrok-free.dev' 

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"