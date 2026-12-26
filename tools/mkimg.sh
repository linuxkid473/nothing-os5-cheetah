#!/bin/sh
# usage: mkimg.sh WORK SCRIPTS -- create, fill, check and shrink the three images
set -e
W=$1; S=$2; E=${E2FS:-/opt/homebrew/opt/e2fsprogs/sbin}
F='^has_journal,^metadata_csum,^64bit,ext_attr,resize_inode,dir_index,filetype,extent,flex_bg,sparse_super,large_file,huge_file,uninit_bg,dir_nlink,extra_isize'
mkdir -p $W/out
# name:size in MiB:inodes:mount point. Sizes are the content plus a small margin;
# resize2fs -M does not shrink these, so they are made at size. populate fails if one is too small.
for spec in system:1724:4096:/ system_ext:1288:2048:/system_ext product:3664:1536:/product; do
  IFS=: read -r p mb inodes mnt <<SPEC
$spec
SPEC
  rm -f "$W/out/$p.img"
  $E/mke2fs -q -t ext4 -O "$F" -b 4096 -I 256 -N $inodes -m 0 -L $p -M $mnt "$W/out/$p.img" ${mb}M
done
docker run --rm --privileged -v "$W:/w" -v "$S:/s:ro" "${IMAGE:-nos-port}" python3 -I /s/populate.py /w
for p in system system_ext product; do
  # the file the Mac sees must be the one the VM wrote, and e2fsck must find nothing at all to fix
  [ "$(shasum -a 256 "$W/out/$p.img" | cut -d' ' -f1)" = "$(cat "$W/out/$p.sha256-in-vm")" ]
  rm "$W/out/$p.sha256-in-vm"
  report=$($E/e2fsck -fn "$W/out/$p.img" 2>&1)
  case $report in *"Fix?"*)
    # the kernel can leave the two superblock totals stale; recalculating them is the only repair allowed
    other=$(echo "$report" | grep -E 'wrong|Error|error|invalid|corrupt|Clear|Relocat|Unattached' | grep -vE '^Free (blocks|inodes) count wrong \(' || true)
    if [ -n "$other" ]; then echo "$report"; exit 1; fi
    echo "$p: recalculating superblock totals"
    $E/e2fsck -fy "$W/out/$p.img" >/dev/null || [ $? -eq 1 ]
    case $($E/e2fsck -fn "$W/out/$p.img" 2>&1) in *"Fix?"*) exit 1;; esac ;;
  esac
  python3 -I "$S/linkmodes.py" "$W" $p
  $E/e2fsck -fn "$W/out/$p.img" | tail -1
done
