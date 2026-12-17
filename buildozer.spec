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

# Dependencias combinadas de CENTS_FrontEnd y CENTS_BackEnd
# Debajo de requirements o en la sección [app]
requirements = python3==3.11.5,kivy==2.3.1,kivymd==1.2.0,pillow==10.4.0,flask==3.0.3,werkzeug==3.0.6,jinja2==3.1.6,itsdangerous==2.2.0,click==8.1.8,blinker==1.9.0,markupsafe==2.1.5,reportlab==4.2.5
p4a.local_recipes = ./p4a_recipes

# Orientación y pantalla
orientation = portrait, landscape
fullscreen = 0

# Permisos Android
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

# Permitir tráfico HTTP local en claro hacia 127.0.0.1
android.manifest.application_arguments = android:usesCleartextTraffic="true"

# Configuración Android SDK/NDK y arquitecturas
android.api = 33
android.minapi = 21
android.ndk = 25b
android.build_tools_version = 34.0.0
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]

log_level = 2
warn_on_root = 1
