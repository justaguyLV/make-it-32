#!/usr/bin/env python3
"""Turn APK(s) into 32-bit only (armeabi-v7a) APK(s): strip other ABIs, zipalign, re-sign."""
import argparse, glob, os, subprocess, sys, zipfile

KEEP = {"armeabi-v7a", "armeabi"}
SIG_SUFFIX = (".SF", ".RSA", ".DSA", ".EC")


def sdk_tool(name):
    home = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or ""
    found = glob.glob(os.path.join(home, "build-tools", "*", name))
    if not found:
        sys.exit(f"{name} not found in Android SDK build-tools")
    ver = lambda p: [int(x) if x.isdigit() else 0 for x in p.split(os.sep)[-2].replace("-rc", ".").split(".")]
    return sorted(found, key=ver)[-1]


def keystore():
    ks = os.path.expanduser("~/.make-it-32.jks")
    if not os.path.exists(ks):
        subprocess.check_call([
            "keytool", "-genkeypair", "-keystore", ks, "-alias", "key", "-keyalg", "RSA",
            "-keysize", "2048", "-validity", "10000", "-storepass", "android",
            "-keypass", "android", "-dname", "CN=make-it-32"])
    return ks


def abis_of(names):
    out = set()
    for n in names:
        p = n.split("/")
        if p[0] == "lib" and len(p) >= 3:
            out.add(p[1])
    return out


def convert(src, out_dir):
    name = os.path.basename(src)
    base = name[:-4] if name.endswith(".apk") else name
    base = base.replace("-unsigned", "")
    with zipfile.ZipFile(src) as zin:
        abis = abis_of(zin.namelist())
        if abis and not (abis & KEEP):
            return False, f"{name}: native libs exist only for {sorted(abis)} (no 32-bit build inside). " \
                          f"Can't convert a prebuilt APK like this - build it from source instead."
        tmp = os.path.join(out_dir, base + ".tmp.apk")
        with zipfile.ZipFile(tmp, "w") as zout:
            for info in zin.infolist():
                n = info.filename
                if n.startswith("META-INF/") and (n.endswith(SIG_SUFFIX) or n == "META-INF/MANIFEST.MF"):
                    continue
                p = n.split("/")
                if p[0] == "lib" and len(p) >= 3 and p[1] not in KEEP:
                    continue
                zout.writestr(info, zin.read(info), compress_type=info.compress_type)
    aligned = os.path.join(out_dir, base + ".aligned.apk")
    final = os.path.join(out_dir, base + "-32bit.apk")
    subprocess.check_call([sdk_tool("zipalign"), "-p", "-f", "4", tmp, aligned])
    subprocess.check_call([sdk_tool("apksigner"), "sign", "--ks", keystore(), "--ks-pass", "pass:android",
                           "--key-pass", "pass:android", "--out", final, aligned])
    subprocess.check_call([sdk_tool("apksigner"), "verify", final])
    os.remove(tmp); os.remove(aligned)
    kept = sorted(abis & KEEP)
    note = f"native libs: {kept}" if abis else "no native code (pure Java/Kotlin - already runs on 32-bit)"
    return True, f"{os.path.basename(final)}: OK, {note}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apk")
    ap.add_argument("--dir", help="Gradle project dir; picks up build/outputs/**/*.apk")
    ap.add_argument("--out", default="out")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    apks = [a.apk] if a.apk else glob.glob(os.path.join(a.dir, "**", "build", "outputs", "apk", "**", "*.apk"), recursive=True)
    if not apks:
        sys.exit("No APK found.")
    ok_all, lines = True, []
    for apk in apks:
        ok, msg = convert(apk, a.out)
        ok_all &= ok
        lines.append(("OK: " if ok else "FAIL: ") + msg)
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("## 32-bit result\n\n" + "\n\n".join(lines) + "\n")
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
