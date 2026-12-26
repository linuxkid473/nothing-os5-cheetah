#!/bin/bash
# The checks run on a finished build.  tests/review.sh WORKDIR OLD_IMAGE_DIR
# OLD_IMAGE_DIR holds the system, system_ext and product images of a build known to boot (e.g. v27).
set -euo pipefail
REPO=$(cd "$(dirname "$0")/.." && pwd); . "$REPO/tools/env.sh"
W=$(cd "$1" && pwd); OLD=$(cd "$2" && pwd)
echo "== every file in the images against the plan, and e2fsck"; python3 -I "$REPO/tools/checktree.py" "$W"
echo "== privileged-permission gaps that the old build did not have"; python3 -I "$REPO/tools/privapp.py" "$OLD" "$W/out"
echo "== SELinux policy compile and ART verifier, using Android's own tools"
for f in system system_ext product; do ln -f "$W/out/$f.img" "$W/boot-new/$f.img"; done
cp "$W/base/vendor.img" "$W/boot-new/vendor.img"
docker run --rm --privileged -v "$W:/w" -v "$REPO/tools:/s:ro" "$IMAGE" sh /s/review_host.sh new
