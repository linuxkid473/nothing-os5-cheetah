"""Three-way merge of the port's smali changes onto a newer donor.

  smerge.py BASE OURS THEIRS        (decoded jar folders; THEIRS is modified in place)
BASE = old donor, OURS = v27, THEIRS = new donor. Prints every class it touches.
"""
import os, shutil, subprocess, sys


def classes(root):
    d = {}
    for top in sorted(os.listdir(root)):
        if top == "smali" or top.startswith("smali_classes"):
            for r, _, fs in os.walk(os.path.join(root, top)):
                for f in fs:
                    p = os.path.join(r, f)
                    with open(p, "rb") as h:
                        data = h.read()
                    name = data.split(b"\n", 1)[0].split()[-1].decode()  # .class ... Lpkg/Name;
                    assert name not in d, name
                    d[name] = (top, p, data)
    return d


base, ours, theirs = (classes(x) for x in sys.argv[1:4])
root = sys.argv[3]
bad = 0
assert not [c for c in base if c not in ours], "port removed classes"
for c, (top, path, data) in sorted(ours.items()):
    if c not in base:
        assert c not in theirs, f"{c} now exists in the new donor"
        dst = os.path.join(root, top, os.path.relpath(path, os.path.join(sys.argv[2], top)))
        assert not os.path.exists(dst)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(path, dst)
        print("added   ", top, c)
    elif data != base[c][2]:
        if c not in theirs:
            print("MISSING ", c); bad += 1
        elif theirs[c][2] == base[c][2]:
            shutil.copyfile(path, theirs[c][1])
            print("port    ", theirs[c][0], c)
        else:
            r = subprocess.run(["git", "merge-file", "-p", "--diff3", theirs[c][1], base[c][1], path],
                               capture_output=True)
            with open(theirs[c][1], "wb") as h:
                h.write(r.stdout)
            print("CONFLICT" if r.returncode else "merged  ", theirs[c][0], c, theirs[c][1] if r.returncode else "")
            bad += bool(r.returncode)
print("unresolved:", bad)
