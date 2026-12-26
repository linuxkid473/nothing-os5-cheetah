# Linux side of the build: mounting EROFS/ext4 images, and running Android's own arm64 tools in a chroot.
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 erofs-utils util-linux e2fsprogs mount
