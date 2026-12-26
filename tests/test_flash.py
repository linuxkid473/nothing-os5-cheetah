"""flash.py against a fake fastboot: no phone, no USB.   python3 -m unittest discover -s tests"""
import hashlib, os, shutil, subprocess, sys, tempfile, textwrap, unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SIZES = {"system": 1879175168, "system_ext": 1436680192, "product": 3985092608,
         "vendor": 849494016, "vendor_dlkm": 58339328, "system_dlkm": 11739136}

FAKE = '''#!{python}
import os, sys, pathlib
d = pathlib.Path(__file__).parent
a = sys.argv[1:]
if a[:1] == ["-s"]: a = a[2:]
open(d / "log", "a").write(" ".join(a) + "\\n")
state = d / "userspace"
if a == ["devices"]: print("SIM\\tfastboot")
elif a[0] == "reboot": state.write_text("yes" if a[1:] == ["fastboot"] else "no")
elif a[0] == "getvar":
    n = a[1]
    v = {{"product": "cheetah", "unlocked": "yes", "current-slot": "a", "snapshot-update-status": "none",
         "version-bootloader": os.environ.get("SIM_BL", "cloudripper-17.0-17119369"),
         "version-baseband": "g5300q-261030-261119-B-16974952",
         "is-userspace": state.read_text() if state.exists() else "no"}}
    if n.startswith("partition-size:"): v[n] = hex({sizes}[n.split(":")[1][:-2]])
    print(f"{{n}}: {{v[n]}}", file=sys.stderr)
'''

DRIVER = '''
import builtins, sys, time
sys.path.insert(0, sys.argv[1]); import flash
time.sleep = lambda s: None
sys.stdin.isatty = lambda: True
answer = sys.argv[3]
builtins.input = lambda p: p.removeprefix("Type ").removesuffix(": ") if answer == "yes" else "no"
sys.argv = ["flash.py", sys.argv[2], "SIM"]
flash.main()
'''


class Flash(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir)
        shutil.copy(REPO / "flash.py", self.dir)
        sums = []
        for folder in ("images", "rollback"):
            (self.dir / folder).mkdir()
            for p in ("system", "system_ext", "product"):
                data = f"{folder}-{p}".encode() * 100
                (self.dir / folder / f"{p}.img").write_bytes(data)
                sums.append(f"{hashlib.sha256(data).hexdigest()}  {folder}/{p}.img")
        (self.dir / "SHA256SUMS").write_text("\n".join(sums) + "\n")
        self.fake = self.dir / "fastboot"
        self.fake.write_text(FAKE.format(python=sys.executable, sizes=SIZES))
        self.fake.chmod(0o755)

    def flash(self, mode, answer="yes", **env):
        r = subprocess.run([sys.executable, "-B", "-c", DRIVER, str(self.dir), mode, answer], capture_output=True,
                           text=True, env={**os.environ, "FASTBOOT": str(self.fake), **env})
        log = (self.dir / "log").read_text().splitlines() if (self.dir / "log").exists() else []
        writes = [l for l in log if " flash " in f" {l} " or l.startswith("resize")]
        return r, writes, log

    def test_update_writes_only_the_three_partitions_and_never_wipes(self):
        r, writes, log = self.flash("update")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(l.split()[3] for l in writes if l.startswith("-S")),
                         ["product_a", "system_a", "system_ext_a"])
        self.assertFalse([l for l in log if "-w" in l.split() or l.startswith(("erase", "format"))])

    def test_rollback_uses_the_rollback_folder(self):
        r, writes, _ = self.flash("rollback")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(all("/rollback/" in l for l in writes if l.startswith("-S")))

    def test_no_confirmation_writes_nothing(self):
        r, writes, _ = self.flash("update", answer="no")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(writes, [])

    def test_wrong_bootloader_writes_nothing(self):
        r, writes, _ = self.flash("update", SIM_BL="cloudripper-17.0-16334835")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(writes, [])

    def test_bad_checksum_writes_nothing(self):
        (self.dir / "images/system.img").write_bytes(b"corrupt")
        r, writes, log = self.flash("update")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(log, [])


if __name__ == "__main__":
    unittest.main()
