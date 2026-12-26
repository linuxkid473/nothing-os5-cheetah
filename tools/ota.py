"""Read an official Android OTA zip over HTTP range requests; extract full-OTA partitions.

  ota.py info URL                      metadata + per-partition size/sha256 (reads only the manifest)
  ota.py extract URL OUTDIR PART...    write PART.img from a FULL OTA and check it against the manifest
"""
import bz2, hashlib, io, json, lzma, os, struct, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor


def fetch(url, a, n):
    for attempt in range(8):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={a}-{a + n - 1}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                assert r.status == 206
                b = r.read()
            assert len(b) == n, (len(b), n)
            return b
        except Exception as e:
            err = e
            time.sleep(3 * (attempt + 1))
    raise SystemExit(f"download failed at {a}+{n}: {err}")


def zip_index(url):
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
        total = int(r.headers["content-length"])
    tail = fetch(url, total - min(total, 70000), min(total, 70000))
    e = tail.rfind(b"PK\x05\x06")
    count, size, off = struct.unpack_from("<HII", tail, e + 10)
    if off == 0xFFFFFFFF or size == 0xFFFFFFFF:
        l = tail.rfind(b"PK\x06\x07")
        z64, = struct.unpack_from("<Q", tail, l + 8)
        rec = fetch(url, z64, 56)
        count, size, off = struct.unpack_from("<QQQ", rec, 32)
    cd = fetch(url, off, size)
    out, o = {}, 0
    for _ in range(count):
        method, = struct.unpack_from("<H", cd, o + 10)
        csize, usize, nl, xl, cl = struct.unpack_from("<IIHHH", cd, o + 20)
        local, = struct.unpack_from("<I", cd, o + 42)
        name = cd[o + 46:o + 46 + nl].decode()
        extra = cd[o + 46 + nl:o + 46 + nl + xl]
        x = 0
        while x + 4 <= len(extra):
            tag, ln = struct.unpack_from("<HH", extra, x)
            if tag == 1:
                vals = list(struct.unpack_from(f"<{ln // 8}Q", extra, x + 4))
                if usize == 0xFFFFFFFF: usize = vals.pop(0)
                if csize == 0xFFFFFFFF: csize = vals.pop(0)
                if local == 0xFFFFFFFF: local = vals.pop(0)
            x += 4 + ln
        head = fetch(url, local, 30)
        hn, hx = struct.unpack_from("<HH", head, 26)
        out[name] = (method, local + 30 + hn + hx, csize)
        o += 46 + nl + xl + cl
    return out


def fields(b):
    o = 0
    def varint():
        nonlocal o
        v = s = 0
        while True:
            c = b[o]; o += 1
            v |= (c & 127) << s; s += 7
            if c < 128: return v
    while o < len(b):
        key = varint()
        f, w = key >> 3, key & 7
        if w == 0: yield f, varint()
        elif w == 2:
            n = varint(); yield f, b[o:o + n]; o += n
        elif w == 1: yield f, b[o:o + 8]; o += 8
        elif w == 5: yield f, b[o:o + 4]; o += 4
        else: raise ValueError("bad wire type")


def msg(b):
    d = {}
    for f, v in fields(b):
        d.setdefault(f, []).append(v)
    return d


def manifest(url):
    idx = zip_index(url)
    method, start, size = idx["payload.bin"]
    assert method == 0
    h = fetch(url, start, 24)
    assert h[:4] == b"CrAU"
    ver, msize = struct.unpack_from(">QQ", h, 4)
    ssize, = struct.unpack_from(">I", h, 20)
    m = msg(fetch(url, start + 24, msize))
    parts = {}
    for raw in m[13]:
        p = msg(raw)
        info = lambda k: (msg(p[k][0])[1][0], msg(p[k][0])[2][0].hex()) if k in p else None
        parts[p[1][0].decode()] = {"old": info(6), "new": info(7), "ops": p.get(8, [])}
    meta = {}
    if "META-INF/com/android/metadata" in idx:
        mm, ms, mn = idx["META-INF/com/android/metadata"]
        import zlib
        raw = fetch(url, ms, mn)
        meta = (zlib.decompress(raw, -15) if mm == 8 else raw).decode()
    return meta, m.get(3, [4096])[0], parts, start + 24 + msize + ssize


def extract(url, outdir, names):
    meta, bs, parts, data0 = manifest(url)
    for name in names:
        p = parts[name]
        assert p["old"] is None, "not a full OTA"
        size, want = p["new"]
        out = os.path.join(outdir, name + ".img")
        ops = [msg(o) for o in p["ops"]]
        # group adjacent operation data into ~16 MiB range requests
        groups, cur, begin, end = [], [], None, None
        for op in ops:
            off, ln = op.get(2, [0])[0], op.get(3, [0])[0]
            if ln and cur and (off != end or end - begin > 16 << 20):
                groups.append((begin, end, cur)); cur, begin = [], None
            if ln:
                begin = off if begin is None else begin
                end = off + ln
            cur.append(op)
        if cur: groups.append((begin, end, cur))
        with open(out, "wb") as f:
            f.truncate(size)
            def work(g):
                begin, end, ops = g
                blob = fetch(url, data0 + begin, end - begin) if begin is not None else b""
                res = []
                for op in ops:
                    t = op[1][0]
                    off, ln = op.get(2, [0])[0], op.get(3, [0])[0]
                    d = blob[off - begin:off - begin + ln] if ln else b""
                    if ln and 8 in op:
                        assert hashlib.sha256(d).digest() == op[8][0], "operation data corrupt"
                    ext = [(msg(e).get(1, [0])[0], msg(e)[2][0]) for e in op[6]]
                    total = sum(n for _, n in ext) * bs
                    if t == 0: out_ = d
                    elif t == 1: out_ = bz2.decompress(d)
                    elif t == 8: out_ = lzma.decompress(d)
                    elif t == 6: continue  # ZERO: file is already zero
                    elif t == 14: out_ = subprocess.run(["zstd", "-dc"], input=d, capture_output=True, check=True).stdout
                    else: raise SystemExit(f"unsupported operation type {t}")
                    assert len(out_) <= total
                    pos = 0
                    for s, n in ext:
                        res.append((s * bs, out_[pos:pos + n * bs])); pos += n * bs
                return res
            done = 0
            with ThreadPoolExecutor(6) as ex:
                for i in range(0, len(groups), 12):
                    for res in ex.map(work, groups[i:i + 12]):
                        for pos, chunk in res:
                            f.seek(pos); f.write(chunk)
                    done = min(len(groups), i + 12)
                    print(f"{name}: {done}/{len(groups)}", flush=True)
        with open(out, "rb") as f:
            got = hashlib.file_digest(f, "sha256").hexdigest()
        assert got == want, (name, got, want)
        print(f"{name}: {size} bytes, sha256 matches the official manifest", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "info":
        meta, bs, parts, _ = manifest(sys.argv[2])
        print(meta)
        for n, p in parts.items():
            ops = sum(msg(o).get(3, [0])[0] for o in p["ops"])
            print(n, "download", ops, "old", p["old"], "new", p["new"])
    else:
        extract(sys.argv[2], sys.argv[3], sys.argv[4:])
