#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 SceneLite 工程打包成可安装的 Android APK。"""
import glob
import os
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = "/data/workspace/scene_lite"
BUILD = "/data/workspace/.build"
BT = os.path.join(BUILD, "bt", "android-14")
OUT = os.path.join(ROOT, "out")
FINAL = "/data/workspace/星野调度_SceneLite_v1.7.apk"
AAPT2 = os.path.join(BT, "aapt2")
SHIZUKU_JARS = [
    os.path.join(BUILD, "shizuku", "api", "classes.jar"),
    os.path.join(BUILD, "shizuku", "provider", "classes.jar"),
    os.path.join(BUILD, "shizuku", "aidl", "classes.jar"),
    os.path.join(BUILD, "shizuku", "shared", "classes.jar"),
]
ANNOTATION_JAR = os.path.join(BUILD, "annotation.jar")
FRAMEWORK_JAR = os.path.join(BUILD, "android-all.jar")  # API 30 编译期类库
RESOURCE_JAR = os.path.join(BUILD, "android.jar")       # aapt2 资源库 / D8 android 类库
JAVA_BASE_JAR = os.path.join(BUILD, "java-base.jar")    # D8 java 基础类库


def run(cmd, allow_fail=False):
    print(">> " + " ".join(cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.stdout.strip():
        print(r.stdout.strip()[-1800:], flush=True)
    if r.stderr.strip():
        print("[stderr] " + r.stderr.strip()[-1200:], flush=True)
    if r.returncode != 0 and not allow_fail:
        raise SystemExit("FAILED: " + " ".join(cmd))
    return r


def make_icon():
    try:
        from PIL import Image, ImageDraw
    except Exception as e:
        print("PIL unavailable, skip icon:", e, flush=True)
        return False
    p = os.path.join(ROOT, "res", "drawable", "ic_launcher.png")
    im = Image.new("RGBA", (192, 192), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, 184, 184], radius=46, fill=(14, 22, 44, 255))
    d.arc([30, 30, 162, 162], start=200, end=340, fill=(53, 224, 192, 255), width=12)
    d.arc([44, 44, 148, 148], start=20, end=160, fill=(139, 107, 255, 255), width=9)
    d.ellipse([86, 86, 106, 106], fill=(255, 255, 255, 255))
    d.ellipse([132, 52, 140, 60], fill=(76, 141, 255, 255))
    d.ellipse([52, 126, 58, 132], fill=(53, 224, 192, 255))
    im.save(p)
    print("icon ->", p, flush=True)
    return True


def check_js():
    html = open(os.path.join(ROOT, "assets", "index.html"), encoding="utf-8").read()
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, re.S)
    if not scripts:
        raise SystemExit("inline script not found")
    js = os.path.join(OUT, "check.js")
    open(js, "w", encoding="utf-8").write(scripts[-1])
    r = run(["node", "--check", js])
    if r.returncode != 0:
        raise SystemExit("inline JS has syntax errors")


def main():
    flat_dir = os.path.join(OUT, "flat")
    shutil.rmtree(flat_dir, ignore_errors=True)
    os.makedirs(flat_dir, exist_ok=True)
    os.makedirs(os.path.join(OUT, "dex"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "classes"), exist_ok=True)

    check_js()
    if not make_icon():
        mp = os.path.join(ROOT, "AndroidManifest.xml")
        s = open(mp, encoding="utf-8").read()
        s = re.sub(r'\s*android:icon="@drawable/ic_launcher"', "", s)
        open(mp, "w", encoding="utf-8").write(s)

    # 1) 编译资源
    res = os.path.join(ROOT, "res")
    for root, dirs, files in os.walk(res):
        for f in sorted(files):
            src = os.path.join(root, f)
            run([AAPT2, "compile", src, "-o", flat_dir])
    flats = sorted(glob.glob(os.path.join(flat_dir, "*.flat")))
    print("flats:", [os.path.basename(f) for f in flats], flush=True)

    cmd = [AAPT2, "link", "-o", "out/base.apk",
           "-I", os.path.join(BUILD, "android.jar"),
           "--manifest", "AndroidManifest.xml",
           "-A", "assets", "--auto-add-overlay"]
    for f in flats:
        cmd += ["-R", f]
    run(cmd)

    # 2) 编译 Java（含 Shizuku API）
    cp = [FRAMEWORK_JAR, ANNOTATION_JAR] + SHIZUKU_JARS
    run(["java", "-jar", os.path.join(BUILD, "ecj.jar"),
         "-source", "1.8", "-target", "1.8", "-nowarn", "-proc:none",
         "-classpath", os.pathsep.join(cp),
         "-d", "out/classes", "src/com/yuanbao/scenelite/MainActivity.java"])

    classfiles = sorted(glob.glob(os.path.join(OUT, "classes", "**", "*.class"), recursive=True))
    print("class files:", [os.path.basename(c) for c in classfiles], flush=True)
    if not classfiles:
        raise SystemExit("no class files produced")

    # 3) dex（把 Shizuku API 一并打进 dex）
    run(["java", "-cp", os.path.join(BT, "lib", "d8.jar"), "com.android.tools.r8.D8",
         "--release", "--min-api", "23", "--lib", RESOURCE_JAR,
         "--lib", JAVA_BASE_JAR, "--output", "out/dex"] + classfiles + SHIZUKU_JARS)

    dex = os.path.join(OUT, "dex", "classes.dex")
    with zipfile.ZipFile(os.path.join(OUT, "base.apk"), "a", compression=zipfile.ZIP_DEFLATED) as z:
        z.write(dex, "classes.dex")

    # 4) 对齐
    run([os.path.join(BT, "zipalign"), "-f", "4", "out/base.apk", "out/aligned.apk"])

    # 5) 签名
    ks = os.path.join(BUILD, "debug.keystore")
    if not os.path.exists(ks):
        run(["keytool", "-genkeypair", "-keystore", ks, "-storetype", "PKCS12",
             "-alias", "androiddebugkey", "-keyalg", "RSA", "-keysize", "2048",
             "-validity", "10000", "-storepass", "android", "-keypass", "android",
             "-dname", "CN=SceneLite, OU=Dev, O=Yuanbao, L=Guigang, ST=Guangxi, C=CN"])
    run([os.path.join(BT, "apksigner"), "sign",
         "--ks", ks, "--ks-key-alias", "androiddebugkey",
         "--ks-pass", "pass:android", "--key-pass", "pass:android",
         "--v1-signing-enabled", "true", "--v2-signing-enabled", "true",
         "--min-sdk-version", "23", "--out", FINAL, "out/aligned.apk"])

    # 6) 校验
    run([os.path.join(BT, "apksigner"), "verify", "--verbose", FINAL])
    r = run([AAPT2, "dump", "badging", FINAL], allow_fail=True)
    print("\n== badging ==\n" + r.stdout[:1600], flush=True)
    print("\nAPK:", FINAL, os.path.getsize(FINAL), "bytes", flush=True)


if __name__ == "__main__":
    main()
