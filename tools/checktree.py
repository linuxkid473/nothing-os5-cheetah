"""Read the built images back and compare every file with the plan.  checktree.py WORK [IMGDIR]"""
import hashlib, json, os, stat, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ext4idx import Ext4

W = sys.argv[1]
imgdir = sys.argv[2] if len(sys.argv) > 2 else f"{W}/out"
donor = {p: json.load(open(f"{W}/idx/donor1127-{p}.json")) for p in ("system", "system_ext", "product")}
total = 0
for part in donor:
    plan = json.load(open(f"{W}/plan-{part}.json"))
    fs = Ext4(f"{imgdir}/{part}.img")
    got = fs.index()
    bad = [("missing", p) for p in plan if p not in got] + [("extra", p) for p in got if p not in plan]
    for path, e in plan.items():
        r = got.get(path)
        if r is None:
            continue
        for k in ("mode", "uid", "gid", "link"):
            if e.get(k) != r.get(k):
                bad.append((k, path, e.get(k), r.get(k)))
        want = {n: bytes.fromhex(v).rstrip(b"\0") if n == "security.selinux" else bytes.fromhex(v)
                for n, v in e["x"].items()}
        have = {n: bytes.fromhex(v).rstrip(b"\0") if n == "security.selinux" else bytes.fromhex(v)
                for n, v in r["x"].items()}
        if want != have:
            bad.append(("xattr", path, want, have))
        src = e.get("src")
        if stat.S_ISREG(e["mode"]):
            if src == "donor":
                sha = donor[part][path]["sha"]
            elif src.startswith("donor:"):
                p, x = src[6:].split("/", 1)
                sha = donor[p]["/" + x]["sha"]
            else:
                with open(f"{W}/{src}", "rb") as f:
                    sha = hashlib.file_digest(f, "sha256").hexdigest()
            total += 1
            if sha != r.get("sha"):
                bad.append(("content", path))
    check = subprocess.run([os.environ.get("E2FS", "/opt/homebrew/opt/e2fsprogs/sbin") + "/e2fsck", "-fn", f"{imgdir}/{part}.img"],
                           capture_output=True, text=True)
    if "Fix?" in check.stdout:
        bad.append(("e2fsck", check.stdout))
    print(f"{part}: {len(plan)} entries, e2fsck exit {check.returncode}, problems {len(bad)}", bad[:10])
print("regular files verified:", total)
