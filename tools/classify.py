"""Where each v27 file came from: the Nothing donor, Pixel panther stock, both, or neither."""
import collections, json, os, sys

idx = sys.argv[1]
load = lambda n: json.load(open(f"{idx}/{n}.json")) if os.path.exists(f"{idx}/{n}.json") or not n.startswith("panther") else {}
kind = lambda r: r["mode"] & 0xF000
content = lambda r: r.get("sha") or r.get("link")
for p in ("system", "system_ext", "product"):
    D, P, V = load(f"donor924-{p}"), load(f"panther-{p}"), load(f"v27-{p}")
    cats = collections.defaultdict(list)
    for path, r in V.items():
        if kind(r) == 0x4000:
            continue
        d, s = D.get(path), P.get(path)
        fd = d and content(d) == content(r)
        fs = s and content(s) == content(r)
        cat = ("both" if fd and fs else "donor" if fd else "pixel" if fs else
               "mod" if (d or s) else "new")
        if cat in ("mod", "new"):
            cat += ":" + ("D" if d else "-") + ("P" if s else "-")
        cats[cat].append(path)
    cats["dropped-donor"] = [x for x, r in D.items() if x not in V and kind(r) != 0x4000]
    cats["dropped-pixel"] = [x for x, r in P.items() if x not in V and kind(r) != 0x4000 and x not in D]
    json.dump(cats, open(f"{idx}/class-{p}.json", "w"), indent=1)
    print("==", p, {k: len(v) for k, v in sorted(cats.items())})
