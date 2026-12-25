[app]

title = SUPER JUMP ADVENTURE
package.name = superjumpadventure
package.domain = org.hilairej541design

source.dir = .
source.include_exts = py,png,jpg,jpeg,wav,mp3,ttf,json,txt

version = 1.0.0

requirements = python3,pygame

orientation = landscape
fullscreen = 1

android.permissions = INTERNET

android.api = 35
android.sdk_path = /usr/local/lib/android/sdk
android.minapi = 23
android.archs = arm64-v8a

android.skip_update = True
android.accept_sdk_license = True

p4a.bootstrap = sdl2

[buildozer]

log_level = 2
warn_on_root = 1

