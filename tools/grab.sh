# in container: copy listed files (partition/path lines) from EROFS images: grab.sh IMGDIR LIST OUTDIR
set -e
for p in system system_ext product; do mkdir -p /m/$p; mount -t erofs -o loop,ro /w/$1/$p.img /m/$p; done
while read -r f; do [ -e "/m/$f" ] || continue; mkdir -p "/w/$3/$(dirname "$f")"; cp "/m/$f" "/w/$3/$f"; done < /w/$2
chmod -R a+rX /w/$3
