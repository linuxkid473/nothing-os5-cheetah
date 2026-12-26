"""Write the file manifest of the new images: donor tree + the port's changes.

  plan.py WORK
WORK/plan-{partition}.json maps path -> {mode, uid, gid, x, link?, src?}; src is
"donor" (same path in the new Nothing image) or a file path relative to WORK.
"""
import json, os, re, sys

W = sys.argv[1]
load = lambda n: json.load(open(f"{W}/idx/{n}.json"))
# removed by the port author and deliberately removed again
DROP = {"system": ["/system/framework/services.jar.fsv_meta", "/system/framework/nt-services.jar.fsv_meta",
                   "/system/priv-app/FactoryTest"],
        "system_ext": ["/priv-app/NothingOfflineOtaUpdate"], "product": []}
# the port author's own adb key and the rule that forces USB debugging on: left out
LEFT_OUT = {"product": ["/etc/security/adb_keys"], "system": ["/system/etc/init/pixel-port-adb.rc"],
            "system_ext": []}
MERGED_DIR = "merged"


def preopt_dir(part, path):
    if part == "product" and path.startswith("/overlayfs_origin/"):
        return False
    return bool(re.search(r"/(app|priv-app)/[^/]+/oat(/|$)|^/system/framework/oat(/|$)|^/framework/oat(/|$)", path))


for part in ("system", "system_ext", "product"):
    old, new = load(f"donor924-{part}"), load(f"donor1127-{part}")
    v27 = load(f"v27-{part}")
    cur = load(f"cur-{part}") if os.path.exists(f"{W}/idx/cur-{part}.json") else v27
    cls = load(f"class-{part}")
    drop = DROP[part]
    plan = {}
    for path, r in new.items():
        if preopt_dir(part, path) or any(path == d or path.startswith(d + "/") for d in drop):
            continue
        plan[path] = dict(r, src="donor") if "sha" in r else dict(r)

    def take(path, rec, src):
        e = {k: rec[k] for k in ("mode", "uid", "gid", "x", "link") if k in rec}
        if src:
            e["src"] = src
        plan[path] = e

    # files the port changed
    for kind, paths in cls.items():
        if not kind.startswith("mod"):
            continue
        for path in paths:
            if path in LEFT_OUT[part]:
                continue
            merged = f"{MERGED_DIR}/{part}{path}"
            if os.path.exists(f"{W}/{merged}"):
                take(path, new.get(path, cur[path]), merged)
            else:
                a, b = old.get(path), new.get(path)
                assert (a or {}).get("sha") == (b or {}).get("sha"), f"donor changed {part}{path}: needs a merge"
                where = "cur" if os.path.exists(f"{W}/diff/cur/{part}{path}") else "v27"
                take(path, cur[path], f"diff/{where}/{part}{path}")
    # files the port added, and Pixel stock files it copied in
    for kind in cls:
        if not (kind.startswith("new") or kind == "pixel"):
            continue
        for path in cls[kind]:
            if path in LEFT_OUT[part]:
                continue
            if path == "/system/priv-app/EssentialRecorder/EssentialRecorder.apk":
                # a copy of the donor's own recorder, so take the new donor's
                take(path, cur[path], "donor:product/overlayfs_origin/system/noth/priv-app/EssentialRecorder/EssentialRecorder.apk")
            else:
                take(path, cur[path], f"diff/new/{part}{path}")
    # merged files outside the lists above (mac permissions)
    for d, _, files in os.walk(f"{W}/{MERGED_DIR}/{part}"):
        for f in files:
            path = d[len(f"{W}/{MERGED_DIR}/{part}"):] + "/" + f
            take(path, new[path], f"{MERGED_DIR}/{part}{path}")
    # v27 ships build.prop world-readable (the donor has 0600)
    if part == "system":
        plan["/system/build.prop"]["mode"] = 0o100644
    # parents of added files
    for path in list(plan):
        d = os.path.dirname(path)
        while d and d not in plan:
            take(d, cur[d], None)
            d = os.path.dirname(d)
    # the boot image compiled from these jars (mkboot_host.sh); the donor's would be rejected
    if part == "system" and os.path.isdir(f"{W}/boot-new/out/arm64"):
        built = sorted(os.listdir(f"{W}/boot-new/out/arm64"))
        assert len(built) == 72
        for f in built:
            path = f"/system/framework/{f}" if f.endswith(".vdex") else f"/system/framework/arm64/{f}"
            assert "link" not in plan[path]
            plan[path]["src"] = f"boot-new/out/arm64/{f}"
    elif part == "system":
        print("note: no boot image built yet, keeping the donor's")
    for path, e in plan.items():
        src = e.get("src")
        if src and not src.startswith("donor"):
            assert os.path.isfile(f"{W}/{src}"), src
    json.dump(plan, open(f"{W}/plan-{part}.json", "w"), indent=0)
    n = lambda s: sum(1 for e in plan.values() if e.get("src", "").startswith(s))
    print(part, "entries", len(plan), "| from donor", n("donor"), "| merged", n("merged"),
          "| from port", n("diff/new"), "| port-patched", n("diff/v27") + n("diff/cur"))
