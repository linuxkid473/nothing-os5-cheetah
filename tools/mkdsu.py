"""mkdsu.py WORK: make the DSU test package in WORK/dsu from the kit images.

The test copies differ from the kit by two files, so that a hung boot can still be read with logcat:
this Mac's adb public key, and the rule that turns USB debugging on.
"""
import hashlib, json, os, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ext4idx import Ext4

W = sys.argv[1]
OUT = f"{W}/dsu"
E2 = os.environ.get("E2FS", "/opt/homebrew/opt/e2fsprogs/sbin")
os.makedirs(OUT, exist_ok=True)
key = open(os.path.expanduser("~/.android/adbkey.pub"), "rb").read().strip() + b"\n"
assert key.count(b"\n") == 1
open(f"{OUT}/adb_keys", "wb").write(key)
ADD = {"product": ("/etc/security/adb_keys", f"{OUT}/adb_keys"),
       "system": ("/system/etc/init/pixel-port-adb.rc", f"{W}/diff/new/system/system/etc/init/pixel-port-adb.rc")}


def debugfs(img, commands):
    r = subprocess.run([f"{E2}/debugfs", "-w", "-f", "/dev/stdin", img], input=commands,
                       capture_output=True, text=True, check=True)
    errors = [l for l in r.stderr.splitlines() if not l.startswith("debugfs ")]
    assert not errors, errors


for part in ("system", "system_ext", "product"):
    src, img = f"{W}/kit/images/{part}.img", f"{OUT}/{part}.img"
    if os.path.exists(img):
        os.remove(img)
    subprocess.run(["cp", "-c", src, img], check=True)
    if part in ADD:
        path, source = ADD[part]
        folder, name = path.rsplit("/", 1)
        like = json.load(open(f"{W}/idx/v27-{part}.json"))[path]  # as the v27 port shipped it
        label = bytes.fromhex(like["x"]["security.selinux"])
        open(f"{OUT}/label", "wb").write(label.rstrip(b"\0") + b"\0")
        debugfs(img, "".join(f"{c}\n" for c in (
            f"cd {folder}", f'write "{source}" {name}', f'ea_set -f "{OUT}/label" {name} security.selinux',
            f"sif {name} mode 0{like['mode']:o}", f"sif {name} uid {like['uid']}", f"sif {name} gid {like['gid']}",
            f"sif {name} mtime @0x495c0780", f"sif {name} ctime @0x495c0780")))
    check = subprocess.run([f"{E2}/e2fsck", "-fn", img], capture_output=True, text=True)
    assert check.returncode == 0 and "Fix?" not in check.stdout, check.stdout
    before, after = Ext4(src).index(), Ext4(img).index()
    strip = lambda r: {k: v for k, v in r.items() if k != "ino"}
    changed = sorted(p for p in set(before) | set(after) if strip(before.get(p, {})) != strip(after.get(p, {})))
    want = [ADD[part][0]] if part in ADD else []
    assert changed == want, changed
    for p in want:
        print(part, "added", p, oct(after[p]["mode"]), bytes.fromhex(after[p]["x"]["security.selinux"]))
    print(f"{part}: e2fsck clean, {os.path.getsize(img)} bytes, {len(changed)} file differs from the kit")

name = f"{OUT}/nos5-261127-cheetah-dsu.zip"
with zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
    for part in ("system", "system_ext", "product"):  # DSU installs every *.img as <name>_gsi
        z.write(f"{OUT}/{part}.img", f"{part}.img")
with zipfile.ZipFile(name) as z:
    for info in z.infolist():
        with z.open(info) as a, open(f"{OUT}/{info.filename}", "rb") as b:
            assert hashlib.file_digest(a, "sha256").digest() == hashlib.file_digest(b, "sha256").digest()
        assert info.file_size == os.path.getsize(f"{OUT}/{info.filename}")
for f in ("system.img", "system_ext.img", "product.img", "label", "adb_keys"):
    os.remove(f"{OUT}/{f}")
with open(name, "rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
open(f"{OUT}/SHA256SUMS", "w").write(f"{digest}  {os.path.basename(name)}\n")
print(os.path.basename(name), os.path.getsize(name), digest)
