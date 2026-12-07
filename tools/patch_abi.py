#!/usr/bin/env python3
"""Rewrite ABI lists in a Gradle/NDK project so only armeabi-v7a is targeted."""
import os, re, sys

root = sys.argv[1]
ABI = re.compile(r"""(["'])(arm64-v8a|x86_64|x86)\1""")
changed = 0
for d, _, files in os.walk(root):
    if "/.git" in d or "/build/" in d:
        continue
    for f in files:
        p = os.path.join(d, f)
        if f.endswith((".gradle", ".gradle.kts")):
            old = open(p, encoding="utf-8", errors="ignore").read()
            new = []
            for ln in old.split("\n"):
                if "abiFilters" in ln or (re.search(r"\binclude\b", ln) and ABI.search(ln)):
                    ln = ABI.sub(lambda m: f"{m.group(1)}armeabi-v7a{m.group(1)}", ln)
                new.append(ln)
            txt = "\n".join(new)
            if txt != old:
                open(p, "w", encoding="utf-8").write(txt); changed += 1
        elif f == "Application.mk":
            old = open(p, encoding="utf-8", errors="ignore").read()
            txt = re.sub(r"(?m)^\s*APP_ABI\s*[:+]?=.*$", "APP_ABI := armeabi-v7a", old)
            if txt != old:
                open(p, "w", encoding="utf-8").write(txt); changed += 1
print(f"patched {changed} file(s)")
