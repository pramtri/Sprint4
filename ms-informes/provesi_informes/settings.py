import os
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-lab-latency-demo-key'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# Permitir tráfico desde cualquier IP (Kong, Balanceadores, Otros MS)
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Nuestra app de reportes
    'reportes',
    # Opcional: CORS si vas a probar desde navegador directamente
    'corsheaders',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware', # Opcional
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'provesi_informes.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'provesi_informes.wsgi.application'

# Base de datos por defecto (Solo para satisfacer a Django, no la usaremos)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# --- CONFIGURACIÓN MONGODB (COMPUTED PATTERN) ---
# REEMPLAZA 'IP_PRIVADA_MONGO_DB' CON LA IP REAL DE TU INSTANCIA AWS
MONGO_CONFIG = {
    # Lee MONGO_HOST del sistema, por defecto localhost
    'HOST': os.environ.get("MONGO_HOST", "localhost"),  
    'PORT': 27017,
    'DB_NAME': 'informes_db',
    'USER': 'usuario',
    'PASSWORD': 'password'
}

AUTH_PASSWORD_VALIDATORS = [] # Sin validadores para el lab
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# CORS (Opcional, permite todo)
CORS_ALLOW_ALL_ORIGINS = True