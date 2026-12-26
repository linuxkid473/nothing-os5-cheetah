# Run in a privileged Linux container on an arm64 host: build the framework boot image with
# Android's own dex2oat64, in a chroot made from the images.  mkboot_host.sh TAG
#   /w/apex/TAG/*.img, /w/boot-TAG/{system.img,bcp.txt} ; output /w/boot-TAG/out/arm64
set -e
T=$1
for n in $(seq 0 63); do [ -e /dev/loop$n ] || mknod /dev/loop$n b 7 $n; done
R=/r; mkdir -p $R /mnt/sys
mount -t tmpfs tmpfs $R
mkdir -p $R/apex $R/dev $R/proc $R/data/local/tmp $R/system $R/out/arm64
mount -t ext4 -o loop,ro /w/boot-$T/system.img /mnt/sys
mount --bind /mnt/sys/system $R/system
for a in com.android.art com.android.runtime com.android.i18n com.android.adservices com.android.os.statsd com.android.tzdata; do
  mkdir -p $R/apex/$a
  mount -o loop,ro /w/apex/$T/$a.img $R/apex/$a
done
mount --bind /dev $R/dev
mount -t proc proc $R/proc
export LD_LIBRARY_PATH=/apex/com.android.art/lib64:/apex/com.android.runtime/lib64/bionic:/apex/com.android.i18n/lib64:/apex/com.android.os.statsd/lib64:/system/lib64
export ANDROID_ROOT=/system ANDROID_ART_ROOT=/apex/com.android.art ANDROID_I18N_ROOT=/apex/com.android.i18n ANDROID_DATA=/data ANDROID_TZDATA_ROOT=/apex/com.android.tzdata
D="/system/bin/linker64 /apex/com.android.art/bin/dex2oat64"
jars=$(cat /w/boot-$T/bcp.txt); BCP=$(echo $jars | tr ' ' ':')
EXT=/apex/com.android.adservices/javalib/framework-adservices.jar
common="--instruction-set=arm64 --instruction-set-variant=cortex-a55 --instruction-set-features=default
 --compiler-filter=speed-profile --image-format=lz4hc --android-root=/system --avoid-storing-invocation --copy-dex-files=false
 --generate-mini-debug-info --runtime-arg -Xms64m --runtime-arg -Xmx512m"
prof="--profile-file=/system/etc/boot-image.prof"
[ -f $R/apex/com.android.art/etc/boot-image.prof ] && prof="--profile-file=/apex/com.android.art/etc/boot-image.prof $prof"
dirty=""; [ -f $R/system/etc/dirty-image-objects ] && dirty="--dirty-image-objects=/system/etc/dirty-image-objects"
pre=""; [ -f $R/system/etc/preloaded-classes ] && pre="--preloaded-classes=/system/etc/preloaded-classes"
args=""; for j in $jars; do args="$args --dex-file=$j --dex-location=$j"; done
chroot $R $D $common $prof $dirty $pre $args --base=0x70000000 --image=/out/arm64/boot.art \
  --oat-file=/out/arm64/boot.oat --oat-location=/system/framework/arm64/boot.oat \
  --runtime-arg -Xbootclasspath:$BCP --runtime-arg -Xbootclasspath-locations:$BCP 2>&1 | grep -v -i propert | tail -15
ls $R/out/arm64/boot.art >/dev/null
chroot $R $D $common --dex-file=$EXT --dex-location=$EXT --boot-image=/out/boot.art \
  --image=/out/arm64/boot.art --oat-file=/out/arm64/boot.oat \
  --runtime-arg -Xbootclasspath:$BCP:$EXT --runtime-arg -Xbootclasspath-locations:$BCP:$EXT 2>&1 | grep -v -i propert | tail -15
# a stand-in for the linker configuration init would generate: dalvikvm needs a "system" namespace
mkdir -p $R/linkerconfig
paths=/apex/com.android.art/lib64:/apex/com.android.runtime/lib64/bionic:/apex/com.android.i18n/lib64:/apex/com.android.os.statsd/lib64:/system/lib64
cat > $R/linkerconfig/ld.config.txt <<CONF
dir.host = /apex/com.android.art/bin/
dir.host = /system/bin/
[host]
additional.namespaces = system,com_android_art,com_android_i18n,com_android_adservices
namespace.default.search.paths = $paths
namespace.default.links = system
namespace.default.link.system.allow_all_shared_libs = true
namespace.system.visible = true
namespace.system.search.paths = $paths:/apex/com.android.art/javalib:/out/arm64
namespace.system.links = default
namespace.system.link.default.allow_all_shared_libs = true
namespace.com_android_art.visible = true
namespace.com_android_art.search.paths = $paths
namespace.com_android_art.links = default
namespace.com_android_art.link.default.allow_all_shared_libs = true
namespace.com_android_i18n.visible = true
namespace.com_android_i18n.search.paths = $paths
namespace.com_android_i18n.links = default
namespace.com_android_i18n.link.default.allow_all_shared_libs = true
namespace.com_android_adservices.visible = true
namespace.com_android_adservices.search.paths = $paths
namespace.com_android_adservices.links = default
namespace.com_android_adservices.link.default.allow_all_shared_libs = true
CONF
# native public libraries need more APEXes than this chroot has; the test is only about the boot image
: > $R/data/local/tmp/empty
mount --bind $R/data/local/tmp/empty $R/system/etc/public.libraries.txt
# load test: a fresh runtime using only the new image
chroot $R /system/bin/linker64 /apex/com.android.art/bin/dalvikvm64 -Xuse-stderr-logger -verbose:image -Xnorelocate \
  -Ximage:/out/boot.art:/out/boot-framework-adservices.art \
  -Xbootclasspath:$BCP:$EXT -Xbootclasspath-locations:$BCP:$EXT -cp /system/framework/am.jar NoSuchClass > $R/out/load.log 2>&1 || echo "load test exit $?"
rm -rf /w/boot-$T/out; mkdir -p /w/boot-$T/out
cp -r $R/out/. /w/boot-$T/out/
chmod -R a+rX /w/boot-$T/out
