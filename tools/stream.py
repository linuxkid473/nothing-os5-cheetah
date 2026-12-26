"""Write the concatenation of several URLs to stdout, resuming with Range requests on errors."""
import sys, time, urllib.request
for url in sys.argv[1:]:
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
        total = int(r.headers["content-length"])
    pos = fails = 0
    while pos < total:
        try:
            end = min(total, pos + (32 << 20)) - 1
            req = urllib.request.Request(url, headers={"Range": f"bytes={pos}-{end}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                assert r.status == 206
                b = r.read()
            assert len(b) == end - pos + 1
        except Exception as e:
            fails += 1
            print("retry", url[-3:], pos, e, file=sys.stderr, flush=True)
            if fails > 20: raise
            time.sleep(10); continue
        fails = 0
        sys.stdout.buffer.write(b)
        pos += len(b)
        print(f"{url[-3:]} {pos * 100 // total}%", file=sys.stderr, flush=True)
