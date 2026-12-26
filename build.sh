#!/bin/bash
# Build Nothing OS 5.0 C5.0-261127-1550 for Pixel 7 Pro from public downloads.
#   ./build.sh WORKDIR [stage...]      stages: fetch index extract patch images kit   (default: all)
# Needs about 40 GB free in WORKDIR, Docker (privileged, on an arm64 host), and the tools in tools/env.sh.
set -euo pipefail
REPO=$(cd "$(dirname "$0")" && pwd)
T=$REPO/tools
. "$T/env.sh"
[ $# -ge 1 ] || { sed -n '2,4p' "$0"; exit 2; }
mkdir -p "$1"; W=$(cd "$1" && pwd); shift
STAGES=${*:-fetch index extract patch images kit}
PY() { python3 -I "$@"; }
in_linux() { docker run --rm --privileged -v "$W:/w" -v "$T:/s:ro" "$IMAGE" "$@"; }

V27=https://github.com/riffifi/nothing-os5-pixel7/releases/download/v27
OTA_924=https://android.googleapis.com/packages/ota-api/package/a557ce052fc25faeb74aa2c44235ba3b4901222f.zip
LOGICAL_1127=https://github.com/spike0en/nothing_archive/releases/download/Metroid_C5.0-261127-1550/Metroid_C5.0-261127-1550-image-logical.tar.zst
FACTORY=https://dl.google.com/developers/android/cinnamonbun/images/factory/cheetah_beta-dp11.261109.014-factory-90043436.zip

check_sha() { echo "$2  $1" | shasum -a 256 -c - >/dev/null || { echo "wrong checksum: $1"; exit 1; }; }

fetch() {
  mkdir -p "$W"/{v27,donor-260924,donor-261127,base}
  for p in system system_ext product; do
    curl -fsSL "$V27/$p.img.zst" | zstd -d > "$W/v27/$p.img"
  done
  check_sha "$W/v27/system.img" 7ec4f42c6f524d827e808a0da088719fa6d8076e96717b326dc7cd69d15f50ee
  check_sha "$W/v27/system_ext.img" 0f3965972d182987e0df6586948ae576b7e71cc005271f8edbf367a7b6f3c33f
  check_sha "$W/v27/product.img" 9a0b49a278b51ca4f559c5b90024003cb0766ac6575252f84f2b372141d414d2
  # official full OTA of the port's donor, straight from Google's OTA server (checked against its manifest)
  PY "$T/ota.py" extract "$OTA_924" "$W/donor-260924" system system_ext product
  # the newer build: a third-party extraction, accepted only if it matches Nothing's official OTA manifest
  PY "$T/stream.py" $LOGICAL_1127.001 $LOGICAL_1127.002 $LOGICAL_1127.003 $LOGICAL_1127.004 \
    | zstd -d | tar -xf - -C "$W/donor-261127" system.img system_ext.img product.img
  check_sha "$W/donor-261127/system.img" bbaa3313569fa1f43e70897d35b05964084eabd9f4b169cd1048f0695d4e034b
  check_sha "$W/donor-261127/system_ext.img" 0c8c88eb0eab5b99b15f3e1243786f75847b9d65ab18a29d8568192a06c5218a
  check_sha "$W/donor-261127/product.img" 8d5b988005dc99fc32ec0b40c9c6c00a01910de41f07d8f2aa09e7f4a879f383
  # Google's factory image, only for the vendor partition used by the checks
  curl -fL -C - -o "$W/base/factory.zip" "$FACTORY"
  unzip -p "$W/base/factory.zip" '*/image-*.zip' > "$W/base/image.zip"
  unzip -o -d "$W/base" "$W/base/image.zip" vendor.img
}

index() {
  docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -t "$IMAGE" "$REPO/docker"
  mkdir -p "$W/idx"
  in_linux sh /s/idx-donor.sh donor924 donor-260924
  in_linux sh /s/idx-donor.sh donor1127 donor-261127
  for p in system system_ext product; do PY "$T/ext4idx.py" "$W/v27/$p.img" "$W/idx/v27-$p.json"; done
  PY "$T/classify.py" "$W/idx"
}

extract() {
  PY - "$W" <<'PYEOF'
import json, sys
W = sys.argv[1]
lists = {"mod": [], "new": []}
for p in ("system", "system_ext", "product"):
    for kind, paths in json.load(open(f"{W}/idx/class-{p}.json")).items():
        if kind.startswith("mod"): lists["mod"] += [p + x for x in paths]
        elif kind.startswith("new") or kind == "pixel": lists["new"] += [p + x for x in paths]
lists["mod"].append("system_ext/etc/selinux/system_ext_mac_permissions.xml")
for n, v in lists.items():
    open(f"{W}/idx/{n}list.txt", "w").write("\n".join(v) + "\n")
PYEOF
  in_linux sh /s/grab.sh donor-260924 idx/modlist.txt diff/donor924
  in_linux sh /s/grab.sh donor-261127 idx/modlist.txt diff/donor1127
  PY "$T/get_ext4.py" "$W/v27" "$W/idx/modlist.txt" "$W/diff/v27"
  PY "$T/get_ext4.py" "$W/v27" "$W/idx/newlist.txt" "$W/diff/new"
}

patch() {
  rm -rf "$W/merged" "$W/diff/cur"
  PY "$REPO/patches/cheetah.py" "$W"

  # smali class names differ only in case in places, so the work folder must be case sensitive
  mkdir -p "$W/smali"
  if [ "$(uname)" = Darwin ]; then
    [ -f "$W/smali.sparseimage" ] || hdiutil create -size 8g -type SPARSE -fs "Case-sensitive APFS" \
      -volname nossmali "$W/smali.sparseimage" >/dev/null 2>&1
    mount | grep -q " on $W/smali " || hdiutil attach "$W/smali.sparseimage" -mountpoint "$W/smali" -nobrowse >/dev/null 2>&1
  fi
  F=system/system/framework
  JARS="$F/framework $F/services $F/nt-services system_ext/framework/qti-telephony-common"
  for s in donor924 v27 cur donor1127; do
    for j in $JARS; do
      src=$W/diff/$s/$j.jar
      [ -f "$src" ] || src=$W/diff/v27/$j.jar   # cheetah.py leaves nt-services alone
      "$JAVA" -Xmx4g -jar "$APKTOOL_JAR" d --no-debug-info -f -o "$W/smali/$s/${j##*/}" "$src" >/dev/null
    done
  done
  # first the port's changes (v27 against its donor), then the Pixel 7 Pro changes on top
  : > "$W/merge.log"
  for n in framework services nt-services qti-telephony-common; do
    PY "$T/smerge.py" "$W/smali/donor924/$n" "$W/smali/v27/$n" "$W/smali/donor1127/$n" >> "$W/merge.log"
  done
  S=$W/smali/donor1127/services
  PY "$T/resolve.py" vibrator "$S/smali_classes3/com/android/server/vibrator/VibratorManagerService.smali"
  [ "$(grep -c '^CONFLICT' "$W/merge.log")" = 1 ] || { echo "unexpected merge conflicts, see $W/merge.log"; exit 1; }
  ! grep -q '^MISSING' "$W/merge.log"
  for n in framework services qti-telephony-common; do
    PY "$T/smerge.py" "$W/smali/v27/$n" "$W/smali/cur/$n" "$W/smali/donor1127/$n" | tee -a "$W/merge.log" | tail -1 | grep -qx 'unresolved: 0'
  done
  # two dex files are at Android's 65,536 method limit: move added and self-contained classes to classes8
  for d in smali smali_classes2 smali_classes3; do
    for f in "$S/$d"/com/android/server/lights/PixelGlyphTorch*.smali \
             "$S/$d"/com/android/server/lights/GlyphFrameReducer.smali \
             "$S/$d"/com/android/server/pm/PixelOemSharedUidBridge.smali \
             "$S/$d"/android/net/NetworkFactory{,Impl,LegacyImpl}.smali \
             "$S/$d"/com/android/server/accessibility/CaptioningManagerImpl.smali; do
      [ -f "$f" ] || continue
      rel=${f#"$S/$d/"}; mkdir -p "$S/smali_classes8/$(dirname "$rel")"; mv "$f" "$S/smali_classes8/$rel"
    done
  done
  PY "$T/jars.py" "$W"

  # text files: three-way merge of the port's changes onto the new donor
  E=system_ext/etc/selinux
  for f in system/system/build.prop system/system/etc/selinux/plat_property_contexts \
           system/system/etc/selinux/plat_sepolicy.cil $E/system_ext_file_contexts $E/system_ext_seapp_contexts \
           $E/system_ext_service_contexts $E/system_ext_sepolicy.cil; do
    mkdir -p "$W/merged/$(dirname $f)"
    git merge-file -p --diff3 "$W/diff/donor1127/$f" "$W/diff/donor924/$f" "$W/diff/v27/$f" > "$W/merged/$f" || \
      [ "$f" = $E/system_ext_seapp_contexts ] || { echo "conflict in $f"; exit 1; }
  done
  PY "$T/resolve.py" seapp "$W/merged/$E/system_ext_seapp_contexts"
  sed 's/^ro\.build\.nothing\.feature\.diff\.device\.panther=/ro.build.nothing.feature.diff.device.cheetah=/' \
    "$W/merged/system/system/build.prop" > "$W/merged/build.prop.tmp"
  mv "$W/merged/build.prop.tmp" "$W/merged/system/system/build.prop"
  PY "$T/binpatch.py" "$W"
  mkdir -p "$W/merged/product/media"; cp "$W/diff/v27/product/media/bootanimation.zip" "$W/merged/product/media/"
}

images() {
  rm -rf "$W/boot-new" "$W/apex"
  PY "$T/plan.py" "$W"; sh "$T/mkimg.sh" "$W" "$T"            # first pass still has Nothing's boot image
  mkdir -p "$W/boot-new"
  PY "$T/apex.py" "$W/out/system.img" "$W/apex/new"
  PY - "$W" "$T" <<'PYEOF'
import sys
W = sys.argv[1]; sys.path.insert(0, sys.argv[2])
from ext4idx import Ext4
fs = Ext4(f"{W}/out/system.img"); idx = fs.index()
d = b"".join(fs.chunks(fs.inode(idx["/system/framework/arm64/boot.oat"]["ino"])))
i = d.find(b"bootclasspath\x00")
cp = d[i + 14:d.find(b"\x00", i + 14)].decode().split(":")
assert len(cp) == 23, cp
open(f"{W}/boot-new/bcp.txt", "w").write(" ".join(cp) + "\n")
PYEOF
  ln -f "$W/out/system.img" "$W/boot-new/system.img"
  in_linux sh /s/mkboot_host.sh new
  grep -q 'ClassNotFoundException: NoSuchClass' "$W/boot-new/out/load.log"   # the runtime started from the image
  PY "$T/plan.py" "$W"; sh "$T/mkimg.sh" "$W" "$T"            # second pass with the matching boot image
  PY "$T/checktree.py" "$W"
}

kit() {
  mkdir -p "$W/kit/images"
  cp "$W"/out/{system,system_ext,product}.img "$W/kit/images/"
  cp "$REPO/flash.py" "$W/kit/"
  (cd "$W/kit" && shasum -a 256 images/*.img > SHA256SUMS)
  echo "kit ready: $W/kit"
}

for s in $STAGES; do echo "== $s"; $s; done
