# Same chroot as mkboot_host.sh.  review_host.sh TAG: compile the SELinux policy the way init does,
# and run ART's verifier over the patched system server jars.
#   /w/boot-TAG/{system.img,system_ext.img,product.img,vendor.img,bcp.txt,out/}
set -e
T=$1
for n in $(seq 0 63); do [ -e /dev/loop$n ] || mknod /dev/loop$n b 7 $n; done
R=/r; mkdir -p $R /mnt/sys; mount -t tmpfs tmpfs $R
mkdir -p $R/apex $R/dev $R/proc $R/data/local/tmp $R/system $R/system_ext $R/product $R/vendor $R/out $R/linkerconfig
mount -t ext4 -o loop,ro /w/boot-$T/system.img /mnt/sys; mount --bind /mnt/sys/system $R/system
for p in system_ext product vendor; do mount -o loop,ro /w/boot-$T/$p.img $R/$p; done
for a in com.android.art com.android.runtime com.android.i18n com.android.adservices com.android.os.statsd com.android.tzdata; do
  mkdir -p $R/apex/$a; mount -o loop,ro /w/apex/$T/$a.img $R/apex/$a
done
mount --bind /dev $R/dev; mount -t proc proc $R/proc
cp -r /w/boot-$T/out/arm64 $R/out/
export LD_LIBRARY_PATH=/apex/com.android.art/lib64:/apex/com.android.runtime/lib64/bionic:/apex/com.android.i18n/lib64:/apex/com.android.os.statsd/lib64:/system/lib64
export ANDROID_ROOT=/system ANDROID_ART_ROOT=/apex/com.android.art ANDROID_I18N_ROOT=/apex/com.android.i18n ANDROID_DATA=/data

echo "## sepolicy"
V=$(cat $R/vendor/etc/selinux/plat_sepolicy_vers.txt); files=""
for f in /system/etc/selinux/plat_sepolicy.cil /system/etc/selinux/mapping/$V.cil /system/etc/selinux/mapping/$V.compat.cil \
  /system/etc/selinux/plat_sepolicy_genfs_$V.cil \
  /system_ext/etc/selinux/system_ext_sepolicy.cil /system_ext/etc/selinux/mapping/$V.cil /system_ext/etc/selinux/mapping/$V.compat.cil \
  /product/etc/selinux/product_sepolicy.cil /product/etc/selinux/mapping/$V.cil \
  /vendor/etc/selinux/plat_pub_versioned.cil /vendor/etc/selinux/vendor_sepolicy.cil /vendor/odm/etc/selinux/odm_sepolicy.cil; do
  [ -f $R$f ] && files="$files $f"
done
echo "vendor policy version $V;$(echo $files | wc -w) input files"
chroot $R /system/bin/linker64 /system/bin/secilc $files -m -M true -G -N -c 30 -o /out/sepolicy -f /dev/null 2>&1 | grep -v -i -E 'propert|linkerconfig' | head -20
if [ -s $R/out/sepolicy ]; then echo "compiled: $(stat -c %s $R/out/sepolicy) bytes"; else echo "POLICY DID NOT COMPILE"; fi

echo "## verifier"
export ANDROID_LOG_TAGS="*:v"
BCP=$(cat /w/boot-$T/bcp.txt | tr ' ' ':'); EXT=/apex/com.android.adservices/javalib/framework-adservices.jar
ctx=""
for j in /system/framework/services.jar /system/framework/nt-services.jar /system_ext/framework/qti-telephony-common.jar; do
  n=${j##*/}; n=${n%.jar}
  chroot $R /system/bin/linker64 /apex/com.android.art/bin/dex2oat64 --instruction-set=arm64 --compiler-filter=speed --runtime-arg -verbose:verifier --runtime-arg -Xms64m --runtime-arg -Xmx1g \
    --android-root=/system --avoid-storing-invocation --dex-file=$j --dex-location=$j --oat-file=/out/$n.odex \
    --boot-image=/out/boot.art:/out/boot-framework-adservices.art \
    --runtime-arg -Xbootclasspath:$BCP:$EXT --runtime-arg -Xbootclasspath-locations:$BCP:$EXT \
    --runtime-arg -Xuse-stderr-logger '--class-loader-context=PCL[]' > $R/out/$n.log 2>&1 || echo "$n: dex2oat FAILED $?"
  echo "$n: $(grep -c -i -E 'verification (error|failed)|hard failure|failed to verify|rejecting' $R/out/$n.log) verifier complaints, $(stat -c %s $R/out/$n.odex) byte odex"
done
rm -rf /w/boot-$T/review; mkdir -p /w/boot-$T/review; cp $R/out/*.log /w/boot-$T/review/; chmod -R a+rX /w/boot-$T/review
