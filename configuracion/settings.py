"""
Configuración del proyecto Óptica Amaru (Django 5.2 LTS).

Los valores sensibles (clave secreta, datos de la base de datos) NO se escriben
aquí: se leen desde el archivo .env de cada integrante (ver .env.ejemplo).
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# =============================================================================
# RUTAS BASE
# =============================================================================
DIRECTORIO_BASE = Path(__file__).resolve().parent.parent
BASE_DIR = DIRECTORIO_BASE  # Nombre que Django espera internamente

# Carga las variables del archivo .env (si existe)
load_dotenv(DIRECTORIO_BASE / ".env")


def leer_booleano(nombre, valor_por_defecto="0"):
    """Convierte una variable de entorno '1'/'0' en True/False."""
    return os.getenv(nombre, valor_por_defecto) == "1"


# =============================================================================
# SEGURIDAD
# =============================================================================
SECRET_KEY = os.getenv("CLAVE_SECRETA", "solo-para-desarrollo-cambiar-en-produccion")
DEBUG = leer_booleano("MODO_DEPURACION", "1")
ALLOWED_HOSTS = os.getenv("HOSTS_PERMITIDOS", "localhost,127.0.0.1").split(",")


# =============================================================================
# APLICACIONES
# =============================================================================
APLICACIONES_DJANGO = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

# Aplicaciones propias del proyecto (una por módulo)
APLICACIONES_PROYECTO = [
    "apps.nucleo",     # Plantilla base y páginas generales
    "apps.usuarios",   # Usuario, inicio de sesión, registro y Ley 21.719
    "apps.personal",   # Cuentas del personal de la óptica
    "apps.catalogo",   # Catálogo de armazones
    "apps.contacto",   # Sección Contáctanos
]

INSTALLED_APPS = APLICACIONES_DJANGO + APLICACIONES_PROYECTO


# =============================================================================
# MIDDLEWARE
# =============================================================================
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "configuracion.urls"
WSGI_APPLICATION = "configuracion.wsgi.application"


# =============================================================================
# PLANTILLAS (HTML)
# =============================================================================
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Carpeta global de plantillas del proyecto
        "DIRS": [DIRECTORIO_BASE / "plantillas"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # Datos comunes a todas las páginas (nombre de la óptica, etc.)
                "apps.nucleo.contexto.datos_generales",
            ],
        },
    },
]


# =============================================================================
# BASE DE DATOS (MariaDB 10.5 o superior)
# =============================================================================
# Para una prueba rápida sin MariaDB se puede poner USAR_SQLITE=1 en el .env.
# El equipo trabaja SIEMPRE con MariaDB para que todos tengan lo mismo.
if leer_booleano("USAR_SQLITE"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": DIRECTORIO_BASE / "prueba_local.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.getenv("BD_NOMBRE", "optica_amaru"),
            "USER": os.getenv("BD_USUARIO", "root"),
            "PASSWORD": os.getenv("BD_CLAVE", ""),
            "HOST": os.getenv("BD_SERVIDOR", "127.0.0.1"),
            "PORT": os.getenv("BD_PUERTO", "3306"),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# =============================================================================
# USUARIOS Y AUTENTICACIÓN
# =============================================================================
# Modelo de usuario propio (con RUT y rol). Debe existir desde la primera migración.
AUTH_USER_MODEL = "usuarios.Usuario"

LOGIN_URL = "usuarios:ingresar"
LOGOUT_REDIRECT_URL = "usuarios:ingresar"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# La sesión se cierra al cerrar el navegador y dura como máximo 8 horas
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_AGE = 60 * 60 * 8


# =============================================================================
# IDIOMA Y ZONA HORARIA
# =============================================================================
LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True


# =============================================================================
# ARCHIVOS ESTÁTICOS (CSS, JS, IMÁGENES DEL SITIO) Y MULTIMEDIA (SUBIDOS)
# =============================================================================
STATIC_URL = "estaticos/"
STATICFILES_DIRS = [DIRECTORIO_BASE / "estaticos"]
STATIC_ROOT = DIRECTORIO_BASE / "estaticos_produccion"

MEDIA_URL = "multimedia/"
MEDIA_ROOT = DIRECTORIO_BASE / "multimedia"
