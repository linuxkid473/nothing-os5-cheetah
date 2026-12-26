# Every file that differs from Nothing's images

Generated from the file indexes of the build. "Changed" = present in Nothing Phone (3) C5.0-260924-2115 and modified by the port;
"Added" = not in it (from riffifi's v27, including Pixel files it carries). Also removed: all per-app precompiled code
(`oat/` folders), `FactoryTest`, `NothingOfflineOtaUpdate`, two `.fsv_meta` files.

## system: changed (11)

- `/system/build.prop`
- `/system/etc/init/hw/init.nothing.rc`
- `/system/etc/init/hw/init.rc`
- `/system/etc/init/init.factorytest.rc`
- `/system/etc/selinux/plat_property_contexts`
- `/system/etc/selinux/plat_sepolicy.cil`
- `/system/etc/selinux/plat_sepolicy_genfs_202604.cil`
- `/system/framework/framework.jar`
- `/system/framework/nt-services.jar`
- `/system/framework/services.jar`
- `/system/priv-app/NothingX/NothingX.apk`

## system: added (8)

- `/system/etc/init/pixel-hardware-info.rc`
- `/system/etc/permissions/android.hardware.biometrics.face.xml`
- `/system/etc/permissions/android.hardware.telephony.euicc.mep.xml`
- `/system/etc/permissions/pixel-freeform.xml`
- `/system/lib64/android.hardware.security.keymint-V6-ndk.so`
- `/system/lib64/android.system.keystore2-V7-ndk.so`
- `/system/overlay/PixelSettingsHardware/PixelSettingsHardware.apk`
- `/system/priv-app/EssentialRecorder/EssentialRecorder.apk`

## system_ext: changed (30)

- `/etc/init/com.qualcomm.qti.sigma_miracast@1.0-service.rc`
- `/etc/init/com.qualcomm.qti.sigma_miracast_aidl-service.rc`
- `/etc/init/dpmd.rc`
- `/etc/init/frameworks_utils_service.rc`
- `/etc/init/imsvtdaemon.rc`
- `/etc/init/init.factoryflag.rc`
- `/etc/init/loc_sys_service.rc`
- `/etc/init/nt_bpf.rc`
- `/etc/init/nt_core.rc`
- `/etc/init/nt_factorytest.rc`
- `/etc/init/nt_logkit.rc`
- `/etc/init/nt_performance_config.rc`
- `/etc/init/nt_performance_init.rc`
- `/etc/init/nt_sys_rdump_tool.rc`
- `/etc/init/perfservice.rc`
- `/etc/init/qsguard.rc`
- `/etc/init/qspa_system.rc`
- `/etc/init/qspmsvc.rc`
- `/etc/init/sltntc.rc`
- `/etc/init/sxrauxd_ext.rc`
- `/etc/init/tcmd.rc`
- `/etc/init/vendor.qti.hardware.qccsyshal@1.2-service.rc`
- `/etc/init/vendor.qti.qccsyshal_aidl-service.rc`
- `/etc/init/wfdservice.rc`
- `/etc/selinux/system_ext_file_contexts`
- `/etc/selinux/system_ext_seapp_contexts`
- `/etc/selinux/system_ext_sepolicy.cil`
- `/etc/selinux/system_ext_service_contexts`
- `/framework/qti-telephony-common.jar`
- `/lib64/libavenhancements.so`

## system_ext: added (53)

- `/app/OemRilHookService/OemRilHookService.apk`
- `/app/PersistentBackgroundCameraServices/PersistentBackgroundCameraServices.apk`
- `/bin/bluetooth_gci`
- `/bin/gs_watchdogd`
- `/bin/hw/vendor.google.edgetpu_app_service@1.0-service`
- `/bin/wificond`
- `/etc/default-permissions/pixel-port-support.xml`
- `/etc/init/bluetooth_gci.rc`
- `/etc/init/init.gs_watchdogd.rc`
- `/etc/init/vendor.google.edgetpu_app_service@1.0-service.rc`
- `/etc/init/wificond.rc`
- `/etc/permissions/com.google.android.camera.experimental2022_system.xml`
- `/etc/permissions/com.google.android.camera.extensions.xml`
- `/etc/permissions/com.google.pixel.camera.connectivity.xml`
- `/etc/permissions/com.google.pixel.camera.services.cameraidremapper.xml`
- `/etc/permissions/com.google.pixel.camera.services.lyricconfigprovider.xml`
- `/etc/permissions/google-ril.xml`
- `/etc/permissions/oemrilhook.xml`
- `/etc/permissions/pixel-camera-privapp.xml`
- `/etc/permissions/pixel-port-support.xml`
- `/etc/permissions/privapp-permissions-nlport-quicktap.xml`
- `/etc/sysconfig/pixel-port-support.xml`
- `/etc/vintf/manifest/com.google.pixel.camera.services@1.0-service-google.xml`
- `/etc/vintf/manifest/nlport-charge.xml`
- `/etc/vintf/manifest/vendor.google.edgetpu_app_service@1.0-service.xml`
- `/etc/vintf/pixel-port-aocx_framework_compatibility_matrix_system_ext.xml`
- `/etc/vintf/pixel-port-camera_interference_avoidance_framework_compatibility_matrix_system_ext.xml`
- `/etc/vintf/pixel-port-imageprocessing_hal_framework_compatibility_matrix_system_ext.xml`
- `/framework/com.google.android.camera.experimental2022_system.jar`
- `/framework/com.google.android.camera.extensions.jar`
- `/framework/com.google.pixel.camera.connectivity.jar`
- `/framework/com.google.pixel.camera.services.cameraidremapper.jar`
- `/framework/com.google.pixel.camera.services.lyricconfigprovider.jar`
- `/framework/google-ril.jar`
- `/framework/oemrilhook.jar`
- `/lib64/com.google.edgetpu_app_service-V3-ndk.so`
- `/lib64/com.google.edgetpu_vendor_service-V2-ndk.so`
- `/lib64/vendor.samsung_slsi.telephony.hardware.oemservice@1.0.so`
- `/lib64/vendor.samsung_slsi.telephony.hardware.radioExternal@1.0.so`
- `/overlay/PixelFrameworkBindings.apk`
- `/overlay/PixelSettingsHardware.apk`
- `/overlay/PixelSystemuiBindings.apk`
- `/overlay/PixelTelephonyBindings.apk`
- `/priv-app/EuiccSupportPixel/EuiccSupportPixel.apk`
- `/priv-app/EuiccSupportPixelPermissions/EuiccSupportPixelPermissions.apk`
- `/priv-app/Iwlan/Iwlan.apk`
- `/priv-app/NTCamera/lib/arm64/libcameradecision.so`
- `/priv-app/OemRilService/OemRilService.apk`
- `/priv-app/PixelQualifiedNetworksService/PixelQualifiedNetworksService.apk`
- `/priv-app/PixelQuickTap/PixelQuickTap.apk`
- `/priv-app/ShannonIms/ShannonIms.apk`
- `/priv-app/ShannonRcs/ShannonRcs.apk`
- `/priv-app/grilservice/grilservice.apk`

## product: changed (3)

- `/etc/selinux/product_seapp_contexts`
- `/etc/selinux/product_service_contexts`
- `/media/bootanimation.zip`

## product: added (69)

- `/app/PortedNothingCamera/PortedNothingCamera.apk`
- `/etc/default-permissions/pixel-port-support.xml`
- `/etc/permissions/pixel-camera-features.xml`
- `/etc/permissions/pixel-port-support.xml`
- `/etc/sysconfig/pixel-port-support.xml`
- `/etc/sysconfig/ported-nothing-camera.xml`
- `/etc/vintf/pixel-port-compatibility_matrix.xml.xml`
- `/media/audio/alarms/01_trad.ogg`
- `/media/audio/alarms/02_crab.ogg`
- `/media/audio/alarms/03_repeater.ogg`
- `/media/audio/alarms/04_pace.ogg`
- `/media/audio/alarms/05_arp.ogg`
- `/media/audio/alarms/06_reflect.ogg`
- `/media/audio/alarms/07_fidget.ogg`
- `/media/audio/alarms/08_saw.ogg`
- `/media/audio/alarms/09_grains.ogg`
- `/media/audio/alarms/10_shake.ogg`
- `/media/audio/notifications/01_oi!.ogg`
- `/media/audio/notifications/02_swanny.ogg`
- `/media/audio/notifications/03_doub.ogg`
- `/media/audio/notifications/04_hum.ogg`
- `/media/audio/notifications/05_flap.ogg`
- `/media/audio/notifications/06_sharp.ogg`
- `/media/audio/notifications/07_cuckoo.ogg`
- `/media/audio/notifications/08_rude.ogg`
- `/media/audio/notifications/09_croak.ogg`
- `/media/audio/notifications/10_lonba.ogg`
- `/media/audio/notifications/chemical_matrix.ogg`
- `/media/audio/notifications/diode_matrix.ogg`
- `/media/audio/ringtones/01_crossing.ogg`
- `/media/audio/ringtones/02_ripple.ogg`
- `/media/audio/ringtones/03_pulse.ogg`
- `/media/audio/ringtones/04_wings.ogg`
- `/media/audio/ringtones/05_dolphin.ogg`
- `/media/audio/ringtones/06_anna.ogg`
- `/media/audio/ringtones/07_sticks.ogg`
- `/media/audio/ringtones/08_wizard.ogg`
- `/media/audio/ringtones/09_hammer.ogg`
- `/media/audio/ringtones/10_clwb.ogg`
- `/media/audio/ringtones/chemical_nothing.ogg`
- `/media/audio/ringtones/diode_nothing.ogg`
- `/media/audio/ui/ChargingReverse.ogg`
- `/media/audio/ui/ChargingStarted.ogg`
- `/media/audio/ui/Dock.ogg`
- `/media/audio/ui/Effect_Tick.ogg`
- `/media/audio/ui/InCallNotification.ogg`
- `/media/audio/ui/KeypressDelete.ogg`
- `/media/audio/ui/KeypressInvalid.ogg`
- `/media/audio/ui/KeypressReturn.ogg`
- `/media/audio/ui/KeypressSpacebar.ogg`
- `/media/audio/ui/KeypressStandard.ogg`
- `/media/audio/ui/Lock.ogg`
- `/media/audio/ui/LowBattery.ogg`
- `/media/audio/ui/NFCFailure.ogg`
- `/media/audio/ui/NFCInitiated.ogg`
- `/media/audio/ui/NFCSuccess.ogg`
- `/media/audio/ui/NFCTransferComplete.ogg`
- `/media/audio/ui/NFCTransferInitiated.ogg`
- `/media/audio/ui/Trusted.ogg`
- `/media/audio/ui/Undock.ogg`
- `/media/audio/ui/Unlock.ogg`
- `/media/audio/ui/VideoRecord.ogg`
- `/media/audio/ui/VideoStop.ogg`
- `/media/audio/ui/WirelessChargingStarted.ogg`
- `/media/audio/ui/camera_click.ogg`
- `/media/audio/ui/camera_focus.ogg`
- `/media/audio/ui/screenshot.ogg`
- `/priv-app/EuiccGoogle/EuiccGoogle.apk`
- `/priv-app/ImsServiceEntitlement/ImsServiceEntitlement.apk`
