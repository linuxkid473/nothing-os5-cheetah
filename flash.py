#!/usr/bin/env python3
"""Pixel 7 Pro (cheetah): Nothing OS 5.0 C5.0-261127-1550 port, over the December base.

  python3 flash.py check              verify files only, no USB
  python3 flash.py dry-run            show what "update" would run, no USB
  python3 flash.py update SERIAL      flash system, system_ext, product (images/)
  python3 flash.py rollback SERIAL    flash your own earlier images from rollback/ (not shipped)

Needs the phone already on Google DP11.261109.014 (bootloader 17119369), slot A, unlocked,
and in bootloader fastboot (adb reboot bootloader). It writes three logical partitions only:
no bootloader, radio, boot, init_boot (KernelSU stays), vbmeta or vendor, and it never passes -w.
Read README.md first: going back after booting the new system may need a wipe.
"""
import hashlib, os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARTS = ("system", "system_ext", "product")
OTHERS = ("vendor", "vendor_dlkm", "system_dlkm")  # stay as they are, but share the space
EXPECT = {"product": "cheetah", "unlocked": "yes", "current-slot": "a",
          "snapshot-update-status": "none", "version-bootloader": "cloudripper-17.0-17119369",
          "version-baseband": "g5300q-261030-261119-B-16974952"}
GROUP_MAX = 8527020032  # google_dynamic_partitions_a


def verify(folder):
    table = dict(line.split(maxsplit=1)[::-1] for line in (HERE / "SHA256SUMS").read_text().splitlines())
    for p in PARTS:
        name = f"{folder}/{p}.img"
        with (HERE / name).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != table.get(name):
                raise SystemExit(f"Stopped: checksum mismatch: {name}. Nothing was written.")
        print(f"ok  {name}", flush=True)


def main():
    args = sys.argv[1:]
    if args == ["check"]:
        verify("images")
        if (HERE / "rollback").is_dir():
            verify("rollback")
        return
    dry = args == ["dry-run"]
    if not dry and (len(args) != 2 or args[0] not in ("update", "rollback")):
        raise SystemExit(__doc__)
    mode, serial = ("update", "SERIAL") if dry else args
    folder = "images" if mode == "update" else "rollback"
    verify(folder)
    images = {p: HERE / folder / f"{p}.img" for p in PARTS}
    exe = None if dry else shutil.which(os.environ.get("FASTBOOT", "fastboot"))
    if not dry and not exe:
        raise SystemExit("Stopped: fastboot not found (set FASTBOOT)")

    def run(*a, timeout=900):
        print("fastboot " + " ".join(Path(x).name if os.sep in x else x for x in a), flush=True)
        if dry:
            return ""
        r = subprocess.run([exe, "-s", serial, *a], capture_output=True, text=True, timeout=timeout)
        if r.returncode:
            raise SystemExit(f"Stopped: {(r.stderr or r.stdout).strip()}\n"
                             "Keep the phone in fastboot and run the same command again.")
        return r.stdout + r.stderr

    def getvar(name):
        for line in run("getvar", name, timeout=60).splitlines():
            line = line.removeprefix("(bootloader) ").strip()
            if line.startswith(name + ": "):
                return line.split(": ", 1)[1].strip()
        raise SystemExit(f"Stopped: phone did not report {name}")

    def reboot(*target):
        run("reboot", *target, timeout=120)
        if not dry:
            time.sleep(5)

    def check():
        for name, want in EXPECT.items():
            got = want if dry else getvar(name)
            if got != want:
                raise SystemExit(f"Stopped: {name} is {got}, expected {want}.")

    if dry:
        print("\nDRY RUN: nothing is sent to any device. Checks that would be made:")
        for name, want in EXPECT.items():
            print(f"  {name} = {want}")
    else:
        if serial not in run("devices", timeout=60).split():
            raise SystemExit(f"Stopped: {serial} is not in fastboot")
        if getvar("is-userspace") == "yes":
            reboot("bootloader")
        check()
        if not sys.stdin.isatty() or input(f"Type {mode.upper()} {serial}: ").strip() != f"{mode.upper()} {serial}":
            raise SystemExit("Stopped: not confirmed. Nothing was written.")

    reboot("fastboot")
    new = {p: images[p].stat().st_size for p in PARTS}
    if dry:
        order = list(PARTS)
        print(f"  new sizes {new}; total of the three: {sum(new.values())} of {GROUP_MAX} shared with vendor etc.")
    else:
        if getvar("is-userspace") != "yes":
            raise SystemExit("Stopped: phone did not enter fastbootd.")
        check()
        now = {p: int(getvar(f"partition-size:{p}_a"), 16) for p in PARTS + OTHERS}
        total = sum(new.values()) + sum(now[p] for p in OTHERS)
        print(f"logical partitions after flashing: {total} of {GROUP_MAX} bytes")
        if total > GROUP_MAX:
            run("reboot", timeout=120)
            raise SystemExit("Stopped: they would not fit. Nothing was written.")
        order = sorted(PARTS, key=lambda p: new[p] - now[p])  # shrink before growing
    for p in order:
        run("resize-logical-partition", f"{p}_a", str(new[p]))
    for p in order:
        run("-S", "16M", "flash", f"{p}_a", str(images[p]))
    run("reboot", timeout=120)
    print("Done. userdata was not erased." if not dry else "End of dry run.")


if __name__ == "__main__":
    main()
