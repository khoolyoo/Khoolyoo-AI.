[app]
title = Khoolyoo AI
package.name = khoolyooai
package.domain = com.khoolyoo
source.dir = .
source.include_exts = py,kv,png,jpg,json
version = 2.0.0

# NOTE: no "requests" here on purpose. main.py only uses urllib, and "requests"
# pulls in charset-normalizer, whose android wheel broke the previous build.
requirements = python3,kivy,certifi

orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True
