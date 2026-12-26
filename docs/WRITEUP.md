# How this port was made

Written 2026-12-26, the day it was built. The first build took about an hour of work, most of it downloads, on an
Apple Silicon Mac. It started from earlier groundwork: v27 already ported to the Pixel 7 Pro on the December base.

## 0. Ground rules

- A newer Nothing OS from real firmware, or nothing. No edited version or patch strings.
- Do not guess what the port changed: measure it.
- No claim without a check, and say what a check cannot show.

## 1. Find a newer donor

v27 (still riffifi's latest release) is made from Nothing Phone (3) `Metroid` C5.0-260924-2115.
The newest Metroid build found was **C5.0-261127-1550**. A later-dated build exists for the Phone (3a) Lite
(`Galaxian` 261215), but that is a different device, so the same donor phone was kept.

**Getting it, and trusting it.** Nothing publishes a full OTA for 260924 and only an incremental one for 261127, both on
Google's OTA server. The incremental's manifest lists the SHA-256 of every *resulting* partition. So the 261127
partitions can come from a third party ([Nothing Archive](https://github.com/spike0en/nothing_archive)) and still be
proven genuine. `tools/ota.py info URL` reads that manifest with a few HTTP range requests.

| Partition | SHA-256 (matches Nothing's manifest) |
|---|---|
| system | `bbaa3313569fa1f43e70897d35b05964084eabd9f4b169cd1048f0695d4e034b` |
| system_ext | `0c8c88eb0eab5b99b15f3e1243786f75847b9d65ab18a29d8568192a06c5218a` |
| product | `8d5b988005dc99fc32ec0b40c9c6c00a01910de41f07d8f2aa09e7f4a879f383` |

The 260924 images come straight from the official full OTA (`tools/ota.py extract` pulls only the three partitions).

## 2. Reverse the port

Index every file (type, mode, owner, SELinux label, SHA-256) of the donor, of v27, and of Pixel stock, then classify
each v27 file (`tools/classify.py`). Donor images are EROFS, so they are mounted in a Linux container
(`tools/treeidx.py`); v27's are ext4 and read directly (`tools/ext4idx.py`).

The result was far smaller than expected. v27 is **the Nothing images with about 180 files changed or added**:

- precompiled app code removed, plus two apps (`FactoryTest`, `NothingOfflineOtaUpdate`);
- 26 Qualcomm/factory init scripts replaced by a one-line comment;
- SELinux rules for Pixel services;
- four Java libraries patched (`framework`, `services`, `nt-services`, `qti-telephony-common`), with new
  `dev/nlport` classes for Quick Tap, face preview, Glyph via torch, battery share;
- two tiny native patches (two instructions in `libavenhancements.so`, one byte in `NothingX`);
- Pixel radio, eSIM and camera support apps and services, a modified camera, a boot animation.

## 3. Move those changes to the newer build

Nothing changed 7 of the files the port modifies in `system`, 5 in `system_ext` and 1 in `product`. The rest carry over.

**Java code: a three-way merge of smali.** Decompile with apktool (no debug info) on a case-sensitive volume, then per
class: `git merge-file` with base = old donor, ours = v27, theirs = new donor (`tools/smerge.py`).
One conflict in 83 changed classes: Nothing had moved a patched method out of `VibratorManagerService`.

**Then a second merge for the Pixel 7 Pro.** v27 targets the Pixel 7. Five 4-byte dex patches (`patches/cheetah.py`)
skip Qualcomm-only calls and enable face preview, plus one `build.prop` key renamed from `panther` to `cheetah` and
Google's two platform certificates added to `system_ext_mac_permissions.xml`.

**Only changed dex files are replaced** in Nothing's jars (`tools/jars.py`). Two of them were at Android's limit of
65,536 methods per dex, so the added classes and four small ones moved to a new `classes8.dex`.

**Text files** (SELinux policy and contexts, `build.prop`) merged the same three-way way, with one trivial conflict.
**Native patches** were re-found by their surrounding bytes.

**Left out on purpose:** v27 ships `product/etc/security/adb_keys` with its author's personal ADB key, and
`pixel-port-adb.rc`, which turns USB debugging on at every boot. Together they let whoever holds that private key get a
shell over USB without a prompt. **If you run v27, you have both.** Neither is in this build.

## 4. Make the images

`tools/plan.py` writes a manifest: every file, its metadata and its source. `tools/populate.py` fills fresh ext4 images
from it inside Linux, keeping SELinux labels, capabilities and hard links. `tools/checktree.py` then reads the images
back and compares every file with the manifest.

## 5. Rebuild the boot image without a phone

Changing `framework.jar` makes the precompiled boot image stale. Android would fall back to slow startup, and before
this the image was rebuilt on the rooted phone. Instead, `tools/mkboot_host.sh` builds a chroot from the images and
APEXes and runs Android's own arm64 `dex2oat64` in a container.

To check the method before relying on it, it was first run on the previous build: **64 of 72 files came out
byte-identical** to what the phone had compiled for itself (the other 8 differ slightly). Then a fresh ART runtime is
started from the new image as a load test.

It needs a fake `/linkerconfig/ld.config.txt` with `system` and `com_android_*` namespaces, the `statsd` and `tzdata`
APEXes, and an empty `public.libraries.txt`.

## 6. Checks before touching the phone

| Check | Result |
|---|---|
| `e2fsck` on all images, every file against the manifest | clean, 3,967 files |
| Size of dynamic partitions | 7,919,865,856 of 8,527,020,032 bytes |
| SELinux policy compiled with Android's `secilc` against the December vendor policy | compiles |
| Every method of the patched jars compiled by ART with the verifier logging | no failures |
| Privileged-app permissions against allowlists (a common boot-loop cause) | no new gaps |
| Patched classes compared with the port's changes class by class | match |
| Boot image rebuilt from the final `system.img` | 72/72 identical |
| `flash.py` against a fake `fastboot` | 5 tests pass |

## 7. Try it, then install it

**DSU first.** Dynamic System Updates boots a second system once, with separate empty data. Android's installer accepts
every `*.img` in a zip, so `system`, `system_ext` and `product` can all be swapped. `tools/mkdsu.py` makes a test zip
that adds *your own* ADB key, so a hung boot can still be read with `logcat`.

It needs about 25 GB free on the phone, because Android keeps a reserve the size of `super` (8.5 GB).

```
adb push nos5-261127-cheetah-dsu.zip /sdcard/Download/
adb shell am start-activity -n com.android.dynsystem/com.android.dynsystem.VerificationActivity \
  -a android.os.image.action.START_INSTALL -d file:///storage/emulated/0/Download/nos5-261127-cheetah-dsu.zip \
  --el KEY_USERDATA_SIZE 8589934592
```

Confirm the screen lock, wait, tap **Restart**. A second restart returns to the installed system. Remove the test with
`su -c "gsi_tool wipe"` (root) or the "Discard" action on its notification.

**Then the real flash** (`flash.py update`): three logical partitions, no wipe. It booted, with all apps and root intact.

## What went wrong on the way

| Problem | Fix |
|---|---|
| External drive dropped mid-download and lost data | stream `curl \| zstd \| tar` to the internal disk |
| Java 17, 21 and 25 crash (`SIGBUS`) on this macOS | Oracle Java 8 runs apktool |
| apktool overflowed the dex method limit | extra dex file |
| An image came out almost empty, and looked fine to a quick check | the container's shared folder cannot punch holes; copy with `cp --sparse=never`, detach loop devices first, compare hashes |
| `resize2fs -M` silently refused to shrink, images too big for `super` | size them exactly at `mke2fs` |
| `dalvikvm` aborted in the chroot | linker namespaces, more APEXes |

## Reproducing, and how far that has been tested

`./build.sh WORKDIR` runs: `fetch` (about 20 GB of downloads), `index`, `extract`, `patch`, `images`, `kit`.

**The scripts were consolidated after the build.** What has been re-run from this repository:

- `patch` from a clean copy of its inputs: every dex file and every merged file is identical to the released build;
- the manifest step against the released images: all 3,967 files match, except the container of `services.jar`,
  whose contents are identical but which carried a build timestamp (since fixed);
- the flash tests.

**Not re-run as a whole:** `fetch`, `index`, `extract` and `images` from an empty folder, and `docker/Dockerfile`
(the build used an equivalent local image). Expect to fix small things, and please report them.

Requirements: an arm64 host with Docker (privileged containers), Python 3.11+, git, zstd, e2fsprogs, apktool 3.0.3,
Android build-tools 36, Java 8+. Paths are in `tools/env.sh`; defaults are Homebrew's on macOS. The `patch` stage
creates a case-sensitive disk image on macOS.

## What is still unknown

- Behaviour beyond a first boot and light use: calls and data over time, camera modes, NFC payments, eSIM switching,
  wireless charging, battery life.
- The vendor-interface (VINTF) compatibility was not checked off-device.
- Nothing changed many native libraries in 261127. They worked here; that is one phone, briefly.
