"""Read-only ext4 indexer: path -> type, mode, uid, gid, xattrs, size, sha256."""
import hashlib, json, struct, sys


class Ext4:
    def __init__(self, path):
        self.f = open(path, "rb")
        sb = self.read(1024, 1024)
        u32 = lambda o: struct.unpack_from("<I", sb, o)[0]
        u16 = lambda o: struct.unpack_from("<H", sb, o)[0]
        assert u16(56) == 0xEF53
        self.bs = 1024 << u32(24)
        self.ipg = u32(40)
        self.isize = u16(88)
        incompat = u32(96)
        self.dsize = u16(254) if incompat & 0x80 else 32
        self.gdt = self.bs * (u32(20) + 1)

    def read(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    def inode(self, n):
        g, i = divmod(n - 1, self.ipg)
        d = self.read(self.gdt + g * self.dsize, self.dsize)
        table = struct.unpack_from("<I", d, 8)[0]
        if self.dsize >= 64:
            table |= struct.unpack_from("<I", d, 40)[0] << 32
        return self.read(table * self.bs + i * self.isize, self.isize)

    def extents(self, node):
        magic, entries, _, depth = struct.unpack_from("<HHHH", node, 0)
        assert magic == 0xF30A, "non-extent inode"
        for k in range(entries):
            o = 12 + 12 * k
            if depth:
                _, lo, hi = struct.unpack_from("<IIH", node, o)
                yield from self.extents(self.read(((hi << 32) | lo) * self.bs, self.bs))
            else:
                lblk, ln, hi, lo = struct.unpack_from("<IHHI", node, o)
                init = ln <= 32768
                yield lblk, ln if init else ln - 32768, (hi << 32) | lo, init

    def chunks(self, ino):
        size = struct.unpack_from("<I", ino, 4)[0] | struct.unpack_from("<I", ino, 108)[0] << 32
        flags = struct.unpack_from("<I", ino, 32)[0]
        if flags & 0x10000000:  # inline data
            assert size <= 60, "large inline data"
            yield ino[40:40 + size]
            return
        pos = 0
        for lblk, ln, phys, init in self.extents(ino[40:100]):
            start = lblk * self.bs
            if start > pos:
                yield bytes(min(start, size) - pos)
                pos = min(start, size)
            left = min(ln * self.bs, size - pos)
            off = 0
            while left > 0:
                n = min(left, 1 << 20)
                yield self.read(phys * self.bs + off, n) if init else bytes(n)
                off += n
                left -= n
                pos += n
        if pos < size:
            yield bytes(size - pos)

    def xattrs(self, ino):
        out = {}
        names = {1: "user.", 2: "system.posix_acl_access", 4: "trusted.", 6: "security.", 7: "system."}

        def walk(buf, start, base):
            o = start
            while o + 16 <= len(buf) and struct.unpack_from("<I", buf, o)[0]:
                nl, idx, voff, vino, vsize = struct.unpack_from("<BBHII", buf, o)
                name = names.get(idx, "") + buf[o + 16:o + 16 + nl].decode()
                assert not vino
                out[name] = buf[base + voff:base + voff + vsize].hex()
                o += (16 + nl + 3) & ~3

        if self.isize > 128:
            extra = struct.unpack_from("<H", ino, 128)[0]
            o = 128 + extra
            if o + 4 <= len(ino) and struct.unpack_from("<I", ino, o)[0] == 0xEA020000:
                walk(ino, o + 4, o + 4)
        acl = struct.unpack_from("<I", ino, 104)[0]
        if acl:
            block = self.read(acl * self.bs, self.bs)
            walk(block, 32, 0)
        return out

    def index(self):
        result = {}

        def visit(n, path):
            ino = self.inode(n)
            mode = struct.unpack_from("<H", ino, 0)[0]
            uid = struct.unpack_from("<H", ino, 2)[0]
            gid = struct.unpack_from("<H", ino, 24)[0]
            rec = {"ino": n, "mode": mode, "uid": uid, "gid": gid, "x": self.xattrs(ino)}
            kind = mode & 0xF000
            result[path or "/"] = rec
            if kind == 0x4000:
                data = b"".join(self.chunks(ino))
                o = 0
                while o + 8 <= len(data):
                    child, rl, nl, _ = struct.unpack_from("<IHBB", data, o)
                    if rl < 8:
                        break
                    name = data[o + 8:o + 8 + nl].decode()
                    if child and name not in (".", "..", "lost+found"):
                        visit(child, path + "/" + name)
                    o += rl
            elif kind == 0xA000:
                size = struct.unpack_from("<I", ino, 4)[0]
                blocks = struct.unpack_from("<I", ino, 28)[0]
                flags = struct.unpack_from("<I", ino, 32)[0]
                if size < 60 and not flags & 0x80000 and not flags & 0x10000000:
                    rec["link"] = ino[40:40 + size].decode()
                else:
                    rec["link"] = b"".join(self.chunks(ino)).decode()
            elif kind == 0x8000:
                h = hashlib.sha256()
                total = 0
                for c in self.chunks(ino):
                    h.update(c)
                    total += len(c)
                rec["size"], rec["sha"] = total, h.hexdigest()

        visit(2, "")
        return result


if __name__ == "__main__":
    json.dump(Ext4(sys.argv[1]).index(), open(sys.argv[2], "w"))
