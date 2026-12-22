[app]

title = CENTS
package.name = cents
package.domain = org.cents
icon.filename = %(source.dir)s/cents.png

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,sql,json,ttf
source.exclude_dirs = tests, bin, .git, .github, .venv, venv, __pycache__

version = 1.0.0

requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,plyer,pyjnius,flask,werkzeug,jinja2,itsdangerous,click,blinker,markupsafe
orientation = all
fullscreen = 0

android.permissions = INTERNET,CAMERA,READ_MEDIA_IMAGES,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE

android.api = 33
android.minapi = 21
android.ndk = 25b
android.build_tools_version = 34.0.0
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = True

[buildozer]

log_level = 1
warn_on_root = 1
