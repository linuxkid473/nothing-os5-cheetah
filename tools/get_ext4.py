"""get_ext4.py IMGDIR LIST OUTDIR: copy listed files (partition/path lines) out of ext4 images."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ext4idx import Ext4
imgdir, lst, out = sys.argv[1:]
cache = {}
for line in open(lst).read().split("\n"):
    if not line: continue
    part, path = line.split("/", 1)
    if part not in cache:
        fs = Ext4(f"{imgdir}/{part}.img"); cache[part] = (fs, fs.index())
    fs, idx = cache[part]
    r = idx.get("/" + path)
    if r and r["mode"] & 0xF000 == 0x8000:
        os.makedirs(os.path.dirname(f"{out}/{line}"), exist_ok=True)
        with open(f"{out}/{line}", "wb") as f:
            for c in fs.chunks(fs.inode(r["ino"])): f.write(c)
