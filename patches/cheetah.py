#!/usr/bin/env python3
"""The Pixel 7 Pro (cheetah) changes on top of riffifi's v27 (which targets the Pixel 7).

  cheetah.py WORK     reads WORK/diff/v27 and WORK/diff/donor1127
                      writes WORK/diff/cur (patched v27 jars) and WORK/merged (SELinux mac permissions)

Five 4-byte dex patches, plus Google's platform certificates for the Pixel system apps.
The sixth change, the build.prop feature key, is applied by build.sh.
"""
import hashlib, os, shutil, struct, sys, xml.dom.minidom, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
NOP2 = "00000000"
# jar -> {dex: [(offset in the dex, expected bytes, new bytes, what it does)]}
PATCHES = {
    "system/system/framework/framework.jar": {"classes4.dex": [
        (0x65C88A, "38000300", NOP2, "BoostFramework: skip the Qualcomm perf library")]},
    "system/system/framework/services.jar": {
        "classes.dex": [
            (0x84DADE, "38000400", NOP2, "ActiveServices: no AIDL servicetracker"),
            (0x84E192, "38000400", NOP2, "ActiveServices: no HIDL servicetracker")],
        "classes3.dex": [(0x966392, "38000400", NOP2, "ActivityTaskSupervisor: no servicetracker")],
        "classes7.dex": [(0x55E, "39000300", "29000300", "ProtectedFacePreview: enable")]},
    "system_ext/framework/qti-telephony-common.jar": {"classes.dex": [
        (0x51310, "38000300", NOP2, "ScbmHandler: skip the QTI IMS hook")]},
}


def zip_entries(z):
    eocd = z.rfind(b"PK\x05\x06")
    count, _, off = struct.unpack_from("<HII", z, eocd + 10)
    for _ in range(count):
        method, = struct.unpack_from("<H", z, off + 10)
        crc, csize, usize, nl, xl, cl = struct.unpack_from("<IIIHHH", z, off + 16)
        local, = struct.unpack_from("<I", z, off + 42)
        yield z[off + 46:off + 46 + nl].decode(), method, crc, usize, off, local
        off += 46 + nl + xl + cl


def deflate_exact(data, size):
    """Raw deflate stream of exactly `size` bytes, padded with empty stored blocks."""
    for level in range(9, 0, -1):
        for split in range(0, 64):
            c = zlib.compressobj(level, zlib.DEFLATED, -15)
            cut = len(data) - split * 997
            out = c.compress(data[:cut]) + c.flush(zlib.Z_SYNC_FLUSH)
            out += c.compress(data[cut:]) + c.flush(zlib.Z_SYNC_FLUSH)
            pad = size - len(out) - 5
            if pad >= 0 and pad % 5 == 0:
                out += b"\x00\x00\x00\xff\xff" * (pad // 5) + b"\x01\x00\x00\xff\xff"
                d = zlib.decompressobj(-15)
                assert d.decompress(out) == data and d.eof and not d.unused_data and len(out) == size
                return out
    raise ValueError("cannot fit recompressed dex")


def patch_jar(jar, dexes):
    todo = dict(dexes)
    for name, method, crc, size, central, local in list(zip_entries(jar)):
        if name not in todo:
            continue
        nl, xl = struct.unpack_from("<HH", jar, local + 26)
        start = local + 30 + nl + xl
        csize, = struct.unpack_from("<I", jar, central + 20)
        assert method in (0, 8)
        raw = jar[start:start + csize]
        dex = bytearray(zlib.decompress(raw, -15)) if method == 8 else raw
        assert len(dex) == size
        assert zlib.crc32(dex) == crc and zlib.adler32(dex[12:]) == struct.unpack_from("<I", dex, 8)[0]
        for off, old, new, what in todo.pop(name):
            assert dex[off:off + 4] == bytes.fromhex(old), (what, dex[off:off + 4].hex())
            dex[off:off + 4] = bytes.fromhex(new)
            print("  patched:", what)
        dex[12:32] = hashlib.sha1(dex[32:]).digest()
        struct.pack_into("<I", dex, 8, zlib.adler32(dex[12:]))
        jar[start:start + csize] = deflate_exact(bytes(dex), csize) if method == 8 else dex
        new_crc = struct.pack("<I", zlib.crc32(dex))
        jar[central + 16:central + 20] = new_crc
        flags, = struct.unpack_from("<H", jar, local + 6)
        if flags & 8:
            d = start + csize
            d += 4 if jar[d:d + 4] == b"PK\x07\x08" else 0
            assert jar[d:d + 4] == struct.pack("<I", crc)
            jar[d:d + 4] = new_crc
        else:
            jar[local + 14:local + 18] = new_crc
    assert not todo, todo


W = sys.argv[1]
for jar, dexes in PATCHES.items():
    data = bytearray(open(f"{W}/diff/v27/{jar}", "rb").read())
    print(jar)
    patch_jar(data, dexes)
    os.makedirs(os.path.dirname(f"{W}/diff/cur/{jar}"), exist_ok=True)
    open(f"{W}/diff/cur/{jar}", "wb").write(data)

perms = "system_ext/etc/selinux/system_ext_mac_permissions.xml"
xml_in = open(f"{W}/diff/donor1127/{perms}", "rb").read().decode("latin1")
signers = open(f"{HERE}/platform-signers.xml").read().strip()
assert xml_in.count("<policy></policy>") == 1
out = xml_in.replace("<policy></policy>", f"<policy>{signers}</policy>")
xml.dom.minidom.parseString(out.encode("latin1"))
for top in ("diff/cur", "merged"):
    os.makedirs(os.path.dirname(f"{W}/{top}/{perms}"), exist_ok=True)
    open(f"{W}/{top}/{perms}", "wb").write(out.encode("latin1"))
print("platform signers added")
