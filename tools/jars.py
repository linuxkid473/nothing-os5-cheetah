"""Assemble the merged smali and splice only the changed dex files into the new donor's jars.

  jars.py WORK     (WORK has diff/donor1127, diff/cur and smali/donor1127; output in WORK/merged)
"""
import os, shutil, subprocess, sys, zipfile

W = sys.argv[1]
JAVA = os.environ.get("JAVA", "java")
APKTOOL = os.environ["APKTOOL_JAR"]
ALIGN = os.environ.get("BUILD_TOOLS", "/opt/homebrew/share/android-commandlinetools/build-tools/36.0.0") + "/zipalign"
# jar path, dex files to rebuild, extra dex files taken from the currently flashed jar
JARS = [("system/system/framework/framework.jar", ["classes4.dex"], []),
        ("system/system/framework/services.jar", ["classes.dex", "classes2.dex", "classes3.dex", "classes8.dex"],
         ["classes5.dex", "classes6.dex", "classes7.dex"]),
        ("system/system/framework/nt-services.jar", ["classes.dex"], []),
        ("system_ext/framework/qti-telephony-common.jar", ["classes.dex"], [])]

for jar, rebuild, extra in JARS:
    name = os.path.basename(jar)[:-4]
    src = f"{W}/smali/donor1127/{name}"
    for dex in extra:
        shutil.rmtree(f"{src}/smali_{dex[:-4]}", ignore_errors=True)
    built = f"{W}/smali/{name}.built.jar"
    r = subprocess.run([JAVA, "-Xmx6g", "-jar", APKTOOL, "b", "-f", "-o", built, src],
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{name}: build failed\n{r.stdout[-2000:]}{r.stderr[-2000:]}")
    new = zipfile.ZipFile(built)
    donor = zipfile.ZipFile(f"{W}/diff/donor1127/{jar}")
    out = f"{W}/merged/{jar}"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".unaligned"
    with zipfile.ZipFile(tmp, "w") as z:
        for i in donor.infolist():
            z.writestr(i, new.read(i.filename) if i.filename in rebuild else donor.read(i))
        for dex in [d for d in rebuild if d not in donor.namelist()]:
            z.writestr(zipfile.ZipInfo(dex, (2009, 1, 1, 0, 0, 0)), new.read(dex))  # no build time in the jar
        for dex in extra:
            assert dex not in donor.namelist()
            cur = zipfile.ZipFile(f"{W}/diff/cur/{jar}")
            z.writestr(cur.getinfo(dex), cur.read(dex))
    subprocess.run([ALIGN, "-f", "-p", "4", tmp, out], check=True)
    os.remove(tmp)
    print(name, os.path.getsize(out), {n: new.getinfo(n).file_size for n in rebuild},
          "dex version", {new.read(n)[4:7].decode() for n in rebuild})
