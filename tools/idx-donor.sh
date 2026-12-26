# in container: /w = work folder, /s = scripts
set -e
tag=$1; dir=$2
for p in system system_ext product; do
  mkdir -p /m/$p; mount -t erofs -o loop,ro /w/$dir/$p.img /m/$p
  python3 -I /s/treeidx.py /m/$p /w/idx/$tag-$p.json
  umount /m/$p
done
