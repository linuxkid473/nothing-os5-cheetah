"""Linux cannot chmod a symlink; set the donor's mode bits with debugfs.  linkmodes.py WORK PART"""
import json, os, stat, subprocess, sys
W, part = sys.argv[1:]
plan = json.load(open(f"{W}/plan-{part}.json"))
cmds = "".join(f'sif "{p}" mode 0{e["mode"]:o}\n' for p, e in plan.items() if stat.S_ISLNK(e["mode"]))
if cmds:
    r = subprocess.run([os.environ.get("E2FS", "/opt/homebrew/opt/e2fsprogs/sbin") + "/debugfs", "-w", "-f", "/dev/stdin", f"{W}/out/{part}.img"],
                       input=cmds, capture_output=True, text=True, check=True)
    errors = [l for l in r.stderr.splitlines() if not l.startswith("debugfs ")]
    assert not errors, errors[:5]
