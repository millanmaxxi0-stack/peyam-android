#!/usr/bin/env python3
"""
این اسکریپت را دستی اجرا نکن — GitHub Actions خودش این را بعد از `npx cap add android` اجرا می‌کند.
کارش: کپی فایل‌های سفارشی جاوا/ریسورس داخل پروژه‌ی اندروید تازه‌ساخته‌شده، و ویرایش خودکار
AndroidManifest.xml و فایل‌های build.gradle برای پشتیبانی از Firebase Cloud Messaging.
"""
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANDROID = os.path.join(ROOT, 'android')
CUSTOM = os.path.join(ROOT, 'android-custom')


def copy_dir_contents(src, dst):
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        shutil.copy(os.path.join(src, name), os.path.join(dst, name))


def main():
    if not os.path.isdir(ANDROID):
        sys.exit("ERROR: android/ folder not found — run `npx cap add android` first.")

    # 1) Copy custom Java sources
    pkg_dst = os.path.join(ANDROID, 'app', 'src', 'main', 'java', 'com', 'peyam', 'app')
    pkg_src = os.path.join(CUSTOM, 'app', 'src', 'main', 'java', 'com', 'peyam', 'app')
    copy_dir_contents(pkg_src, pkg_dst)
    print("✓ Copied custom Java sources")

    # 2) Copy custom resources
    copy_dir_contents(os.path.join(CUSTOM, 'app', 'src', 'main', 'res', 'layout'),
                       os.path.join(ANDROID, 'app', 'src', 'main', 'res', 'layout'))
    copy_dir_contents(os.path.join(CUSTOM, 'app', 'src', 'main', 'res', 'drawable'),
                       os.path.join(ANDROID, 'app', 'src', 'main', 'res', 'drawable'))
    print("✓ Copied custom resources")

    # 3) Patch AndroidManifest.xml
    manifest_path = os.path.join(ANDROID, 'app', 'src', 'main', 'AndroidManifest.xml')
    with open(manifest_path, 'r', encoding='utf-8') as f:
        manifest = f.read()

    if 'USE_FULL_SCREEN_INTENT' not in manifest:
        permissions = (
            '    <uses-permission android:name="android.permission.VIBRATE" />\n'
            '    <uses-permission android:name="android.permission.WAKE_LOCK" />\n'
            '    <uses-permission android:name="android.permission.USE_FULL_SCREEN_INTENT" />\n'
            '    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />\n'
        )
        manifest = manifest.replace(
            '<uses-permission android:name="android.permission.INTERNET" />',
            '<uses-permission android:name="android.permission.INTERNET" />\n' + permissions,
            1
        )

    if 'PeyamFirebaseMessagingService' not in manifest:
        components = (
            '\n'
            '        <service\n'
            '            android:name=".PeyamFirebaseMessagingService"\n'
            '            android:exported="false">\n'
            '            <intent-filter>\n'
            '                <action android:name="com.google.firebase.MESSAGING_EVENT" />\n'
            '            </intent-filter>\n'
            '        </service>\n'
            '\n'
            '        <activity\n'
            '            android:name=".CallActivity"\n'
            '            android:exported="false"\n'
            '            android:excludeFromRecents="true"\n'
            '            android:launchMode="singleTop"\n'
            '            android:theme="@style/Theme.AppCompat.NoActionBar" />\n'
            '\n'
            '        <receiver\n'
            '            android:name=".PeyamCallActionReceiver"\n'
            '            android:exported="false" />\n'
        )
        manifest = manifest.replace('</application>', components + '    </application>', 1)

    with open(manifest_path, 'w', encoding='utf-8') as f:
        f.write(manifest)
    print("✓ Patched AndroidManifest.xml")

    # 4) Patch root build.gradle — add the google-services classpath
    root_gradle_path = os.path.join(ANDROID, 'build.gradle')
    with open(root_gradle_path, 'r', encoding='utf-8') as f:
        root_gradle = f.read()
    if 'com.google.gms:google-services' not in root_gradle:
        new_root_gradle, count = re.subn(
            r"(classpath ['\"]com\.android\.tools\.build:gradle:[^'\"]+['\"])",
            r"\1\n        classpath 'com.google.gms:google-services:4.4.2'",
            root_gradle, count=1
        )
        if count == 0:
            sys.exit("ERROR: could not find the Android Gradle Plugin classpath line in android/build.gradle to patch.")
        root_gradle = new_root_gradle
    with open(root_gradle_path, 'w', encoding='utf-8') as f:
        f.write(root_gradle)
    print("✓ Patched android/build.gradle")

    # 5) Patch app/build.gradle — apply the plugin + add Firebase dependencies
    app_gradle_path = os.path.join(ANDROID, 'app', 'build.gradle')
    with open(app_gradle_path, 'r', encoding='utf-8') as f:
        app_gradle = f.read()
    if 'firebase-messaging' not in app_gradle:
        app_gradle += (
            "\n\napply plugin: 'com.google.gms.google-services'\n\n"
            "dependencies {\n"
            "    implementation platform('com.google.firebase:firebase-bom:33.1.2')\n"
            "    implementation 'com.google.firebase:firebase-messaging'\n"
            "    implementation 'androidx.appcompat:appcompat:1.6.1'\n"
            "}\n"
        )
    with open(app_gradle_path, 'w', encoding='utf-8') as f:
        f.write(app_gradle)
    print("✓ Patched android/app/build.gradle")

    print("\nAll patches applied successfully.")


if __name__ == '__main__':
    main()
