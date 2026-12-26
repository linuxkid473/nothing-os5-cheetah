"""What Nothing changed between 260924 and 261127, and which of it collides with the port."""
import json, re, sys
idx = sys.argv[1]
load = lambda n: json.load(open(f"{idx}/{n}.json"))
key = lambda r: (r["mode"], r["uid"], r["gid"], r.get("sha"), r.get("link"), tuple(sorted(r["x"].items())))
pre = re.compile(r"\.(odex|vdex|art)(\.fsv_meta)?$")
for p in ("system", "system_ext", "product"):
    A, B, V, c = load(f"donor924-{p}"), load(f"donor1127-{p}"), load(f"v27-{p}"), load(f"class-{p}")
    add = [x for x in B if x not in A and not pre.search(x)]
    rm = [x for x in A if x not in B and not pre.search(x)]
    ch = [x for x in B if x in A and key(A[x]) != key(B[x]) and not pre.search(x) and B[x]["mode"] & 0xF000 != 0x4000]
    ported = {x for k, v in c.items() if k.startswith(("mod", "pixel", "new")) for x in v}
    dropped = set(c["dropped-donor"])
    print(f"===== {p}: added {len(add)} removed {len(rm)} changed {len(ch)}")
    for x in add: print("  +", x)
    for x in rm: print("  -", x, "(port uses it)" if x in ported or x in V else "")
    print("  COLLIDES with port changes:", [x for x in ch if x in ported], [x for x in add if x in ported])
    print("  changed but dropped by port:", [x for x in ch if x in dropped])
    for x in ch:
        if not x.endswith(".apk"): print("  ~", x)
    print("  changed apks:", len([x for x in ch if x.endswith(".apk")]), [x.rsplit("/", 1)[1][:-4] for x in ch if x.endswith(".apk")])
