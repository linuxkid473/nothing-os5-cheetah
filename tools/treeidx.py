"""Index a mounted tree (run as root in Linux). Same record format as ext4idx.py.

  treeidx.py MOUNTPOINT OUT.json
"""
import hashlib, json, os, stat, sys


def index(root):
    result = {}

    def visit(path):
        full = root + path
        st = os.lstat(full)
        rec = {"mode": st.st_mode, "uid": st.st_uid, "gid": st.st_gid,
               "x": {n: os.getxattr(full, n, follow_symlinks=False).hex()
                     for n in os.listxattr(full, follow_symlinks=False)}}
        result[path or "/"] = rec
        if stat.S_ISDIR(st.st_mode):
            for name in sorted(os.listdir(full)):
                if name != "lost+found":
                    visit(path + "/" + name)
        elif stat.S_ISLNK(st.st_mode):
            rec["link"] = os.readlink(full)
        elif stat.S_ISREG(st.st_mode):
            with open(full, "rb") as f:
                rec["size"], rec["sha"] = st.st_size, hashlib.file_digest(f, "sha256").hexdigest()

    visit("")
    return result


if __name__ == "__main__":
    json.dump(index(sys.argv[1]), open(sys.argv[2], "w"))
