[app]

# Название игры (то, что показывается под иконкой)
title = Робот-курьер

# Имя пакета: только латиница в нижнем регистре, без цифр в начале
package.name = robotkurier

# Домен: обратный порядок твоего сайта
package.domain = org.atom1ks

source.dir = .

# Какие файлы включать в сборку
source.include_exts = py,png,jpg,kv,txt

# Версия приложения
version = 1.0

# Библиотеки Python: версии python3 и hostpython3 должны совпадать
requirements = python3==3.10.9,hostpython3==3.10.9,pygame==2.1.0,numpy==v1.26.4

# Явно говорим python-for-android использовать Python 3.10
p4a.python_version = 3.10

# Иконка приложения: положи рядом с main.py файл icon.png
icon.filename = icon.png

# Ориентация: all = вертикально и горизонтально, portrait = только вертикально
orientation = portrait

# Полноэкранный режим
fullscreen = 1

# Android-настройки
android.api = 34
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True

# Разрешения: игра автономная, интернет не нужен
android.permissions =

# Не показывать логи при выпуске
android.release_artifact = apk

# Автоматически принимать лицензии Android SDK
android.accept_sdk_license = True

# Не обновлять SDK самому: всё нужное уже установлено заранее
android.skip_update = True

# Готовый SDK, который уже лежит на раннере GitHub
android.sdk_path = /usr/local/lib/android/sdk

# Готовый NDK, который уже лежит на раннере GitHub
android.ndk_path = /usr/local/lib/android/sdk/ndk/27.3.13750724

[buildozer]

# Уровень логов: 2 = подробный
log_level = 2

warn_on_root = 1
