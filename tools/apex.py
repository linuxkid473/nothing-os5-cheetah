"""apex.py SYSTEM.img OUTDIR: pull the ART, runtime, i18n and adservices APEX payloads out of a system image."""
import io, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ext4idx import Ext4
img, out = sys.argv[1:]
fs = Ext4(img); idx = fs.index()
want = {"com.android.art": "com.google.android.art_compressed.apex",
        "com.android.runtime": "com.android.runtime.apex",
        "com.android.i18n": "com.android.i18n.apex",
        "com.android.tzdata": "com.google.android.tzdata6.apex",
        "com.android.os.statsd": "com.google.android.os.statsd_compressed.apex",
        "com.android.adservices": "com.google.android.adservices_compressed.apex"}
os.makedirs(out, exist_ok=True)
for name, f in want.items():
    data = b"".join(fs.chunks(fs.inode(idx["/system/apex/" + f]["ino"])))
    z = zipfile.ZipFile(io.BytesIO(data))
    if "original_apex" in z.namelist():
        z = zipfile.ZipFile(io.BytesIO(z.read("original_apex")))
    open(f"{out}/{name}.img", "wb").write(z.read("apex_payload.img"))
    print(name, os.path.getsize(f"{out}/{name}.img"))
