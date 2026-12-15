[app]

# Nombre visible y paquete Android
title = CENTS
package.name = cents
package.domain = org.cents

# Código fuente desde la raíz unificada (cents/main.py)
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,sql,json,ttf
source.exclude_dirs = tests, bin, .git, .github, .venv, venv, __pycache__

version = 1.0.0

# Sin flask/werkzeug para evitar el fallo de markupsafe en python-for-android
requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,sqlite3

# Orientación y pantalla
orientation = all
fullscreen = 0

# Permisos Android
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

# Permitir tráfico HTTP local en claro hacia 127.0.0.1
android.manifest.application_arguments = android:usesCleartextTraffic="true"

# Configuración Android SDK/NDK y arquitecturas
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]

log_level = 2
warn_on_root = 1
