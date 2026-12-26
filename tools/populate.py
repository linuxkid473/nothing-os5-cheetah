"""Run as root in Linux: fill empty ext4 images from plan-*.json.  populate.py /w"""
import hashlib, json, os, shutil, stat, subprocess, sys

W = sys.argv[1]
PARTS = ("system", "system_ext", "product")


def mount(*args):
    subprocess.run(["mount", *args], check=True)


# a container only has the loop nodes that existed when it started
for n in range(64):
    if not os.path.exists(f"/dev/loop{n}"):
        os.mknod(f"/dev/loop{n}", stat.S_IFBLK | 0o660, os.makedev(7, n))
for p in PARTS:
    os.makedirs(f"/m/src/{p}", exist_ok=True)
    mount("-t", "erofs", "-o", "loop,ro", f"{W}/donor-261127/{p}.img", f"/m/src/{p}")

for part in PARTS:
    plan = json.load(open(f"{W}/plan-{part}.json"))
    root = f"/m/out/{part}"
    os.makedirs(root, exist_ok=True)
    # loop devices need a file on the VM's own disk, not on the shared folder
    image = f"/var/tmp/{part}.img"
    subprocess.run(["cp", "--sparse=always", f"{W}/out/{part}.img", image], check=True)
    # an explicit loop device, detached before copying: otherwise the last metadata may not be in the file yet
    loop = subprocess.run(["losetup", "-f", "--show", image], check=True, capture_output=True, text=True).stdout.strip()
    mount("-t", "ext4", "-o", "rw", loop, root)
    links, dirs = {}, []
    for path in sorted(plan):
        e = plan[path]
        kind = stat.S_IFMT(e["mode"])
        dst = root + ("" if path == "/" else path)
        src = e.get("src")
        if src == "donor":
            ref = f"/m/src/{part}{path}"
        elif src and src.startswith("donor:"):
            ref = "/m/src/" + src[6:]
        else:
            ref = f"{W}/{src}" if src else f"/m/src/{part}{path}"
        if kind == stat.S_IFDIR:
            if path != "/":
                os.mkdir(dst)
            dirs.append((dst, e, ref))
            continue
        if kind == stat.S_IFLNK:
            os.symlink(e["link"], dst)
        else:
            assert kind == stat.S_IFREG, (path, oct(e["mode"]))
            st = os.stat(ref)
            key = (st.st_dev, st.st_ino) if st.st_nlink > 1 and src == "donor" else None
            if key in links:
                os.link(links[key], dst)
                continue
            shutil.copyfile(ref, dst)
            if key:
                links[key] = dst
        apply = (dst, e, ref)
        os.chown(dst, e["uid"], e["gid"], follow_symlinks=False)
        if kind != stat.S_IFLNK:
            os.chmod(dst, stat.S_IMODE(e["mode"]))
        for name, value in e["x"].items():
            v = bytes.fromhex(value)
            if name == "security.selinux":
                v = v.rstrip(b"\0") + b"\0"
            os.setxattr(dst, name, v, follow_symlinks=False)
        t = int(os.lstat(ref).st_mtime) if os.path.lexists(ref) else 1230768000
        os.utime(dst, (t, t), follow_symlinks=False)
    for dst, e, ref in reversed(dirs):
        os.chown(dst, e["uid"], e["gid"])
        os.chmod(dst, stat.S_IMODE(e["mode"]))
        for name, value in e["x"].items():
            os.setxattr(dst, name, bytes.fromhex(value).rstrip(b"\0") + b"\0")
        t = int(os.stat(ref).st_mtime) if os.path.isdir(ref) else 1230768000
        os.utime(dst, (t, t))
    os.sync()
    v = os.statvfs(root)
    print(part, "used bytes", (v.f_blocks - v.f_bfree) * v.f_frsize, "inodes", v.f_files - v.f_ffree, "mounted", os.path.ismount(root), flush=True)
    subprocess.run(["umount", root], check=True)
    subprocess.run(["blockdev", "--flushbufs", loop], check=True)
    subprocess.run(["losetup", "-d", loop], check=True)
    os.sync()
    # write every byte: the shared folder cannot punch holes, and a partly copied image looks plausible
    subprocess.run(["cp", "--sparse=never", image, f"{W}/out/{part}.img"], check=True)
    with open(image, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    with open(f"{W}/out/{part}.sha256-in-vm", "w") as f:
        f.write(digest)
    os.remove(image)
    print(part, "populated", len(plan), "entries", flush=True)
