"""privapp.py OLD_IMAGE_DIR NEW_IMAGE_DIR: privileged permissions requested by priv-apps but not allowlisted, new build vs current.
With ro.control_privapp_permissions=enforce an entry new to this build could stop the phone booting."""
import io, re, subprocess, sys, zipfile, os, tempfile
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ext4idx import Ext4

W = sys.argv[1]
AAPT = os.environ.get("BUILD_TOOLS", "/opt/homebrew/share/android-commandlinetools/build-tools/36.0.0") + "/aapt2"
tmp = tempfile.mkdtemp()


def load(images):
    parts = {}
    for p, path in images.items():
        fs = Ext4(path)
        parts[p] = (fs, fs.index())
    return parts


def read(fs, idx, path):
    return b"".join(fs.chunks(fs.inode(idx[path]["ino"])))


def manifest(apk, *args):
    z = zipfile.ZipFile(io.BytesIO(apk))
    with zipfile.ZipFile(f"{tmp}/m.apk", "w") as out:
        out.writestr("AndroidManifest.xml", z.read("AndroidManifest.xml"))
    return subprocess.run([AAPT, "dump", *args, f"{tmp}/m.apk"], capture_output=True, text=True).stdout


def scan(images):
    parts = load(images)
    fs, idx = parts["system"]
    tree = manifest(read(fs, idx, "/system/framework/framework-res.apk"), "xmltree", "--file", "AndroidManifest.xml")
    privileged = set()
    for block in re.split(r"\n\s*E: ", tree):
        if block.startswith("permission "):
            name = re.search(r':name\([^)]*\)="([^"]+)"', block)
            level = re.search(r":protectionLevel\([^)]*\)=(\S+)", block)
            if name and level and int(level[1], 0) & 0x10:
                privileged.add(name[1])
    allow, apps = {}, {}
    for p, (fs, idx) in parts.items():
        for path, r in idx.items():
            if r["mode"] & 0xF000 != 0x8000:
                continue
            if re.search(r"/etc/(permissions|sysconfig)/[^/]+\.xml$", path):
                for node in ET.fromstring(read(fs, idx, path)).iter("privapp-permissions"):
                    s = allow.setdefault(node.get("package"), set())
                    s.update(c.get("name") for c in node if c.tag in ("permission", "deny-permission"))
            elif re.search(r"/priv-app/[^/]+/[^/]+\.apk$", path):
                out = manifest(read(fs, idx, path), "permissions")
                pkg = re.search(r"^package: (\S+)", out, re.M)
                req = set(re.findall(r"uses-permission: name='([^']+)'", out))
                apps[pkg[1]] = (f"{p}{path}", req & privileged)
    return len(privileged), {pkg: (path, req - allow.get(pkg, set())) for pkg, (path, req) in apps.items()}


NEW = sys.argv[2]
cur = scan({p: f"{W}/{p}.img" for p in ("system", "system_ext", "product")})
new = scan({p: f"{NEW}/{p}.img" for p in ("system", "system_ext", "product")})
print(f"privileged permissions: {cur[0]} -> {new[0]}; priv-apps: {len(cur[1])} -> {len(new[1])}")
found = 0
for pkg, (path, missing) in sorted(new[1].items()):
    fresh = missing - cur[1].get(pkg, ("", set()))[1]
    if fresh:
        found += 1
        print("NEW gap:", pkg, path, sorted(fresh))
print("apps with a gap that the current build does not have:", found)
