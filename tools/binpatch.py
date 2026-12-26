"""The two native-code patches of v27, re-applied to the new donor's files.  binpatch.py WORK"""
import os, struct, sys, zipfile
W = sys.argv[1]
rd = lambda p: open(p, "rb").read()


def out(path, data):
    os.makedirs(os.path.dirname(f"{W}/merged/{path}"), exist_ok=True)
    open(f"{W}/merged/{path}", "wb").write(data)


# libavenhancements.so: two "mov w1, wzr" become "mov w1, #1", found by the 16 bytes before them
P = "system_ext/lib64/libavenhancements.so"
old, v27, new = (rd(f"{W}/diff/{s}/{P}") for s in ("donor924", "v27", "donor1127"))
data = bytearray(new)
sites = sorted({i & ~3 for i in range(len(old)) if old[i] != v27[i]})
assert len(sites) == 2
for off in sites:
    context = old[off - 16:off + 4]
    assert new.count(context) == 1
    at = new.find(context) + 16
    data[at:at + 4] = v27[off:off + 4]
    print("libavenhancements.so patched at", hex(at))
out(P, data)

# NothingX.apk: one byte inside the stored (uncompressed) lib/arm64-v8a/libbarhopper_v3.so
P = "system/system/priv-app/NothingX/NothingX.apk"
LIB = "lib/arm64-v8a/libbarhopper_v3.so"


def lib(path):
    with zipfile.ZipFile(path) as z:
        i = z.getinfo(LIB)
    d = rd(path)
    n, x = struct.unpack_from("<HH", d, i.header_offset + 26)
    start = i.header_offset + 30 + n + x
    assert i.compress_type == 0
    return d, start, d[start:start + i.file_size]


_, _, a = lib(f"{W}/diff/donor924/{P}")
_, _, b = lib(f"{W}/diff/v27/{P}")
whole, start, c = lib(f"{W}/diff/donor1127/{P}")
assert a == c, "Nothing changed the library: the patch offset needs checking again"
changed = [i for i in range(len(a)) if a[i] != b[i]]
assert len(changed) == 1
data = bytearray(whole)
data[start + changed[0]] = b[changed[0]]
out(P, data)
print("NothingX.apk patched")
