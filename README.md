# Nothing OS 5.0 (C5.0-261127-1550) for Pixel 7 Pro

Unofficial port for **`cheetah` only**, built on [riffifi's Nothing OS 5.0 port for the Pixel 7](https://github.com/riffifi/nothing-os5-pixel7) (v27).
It booted on the first try, on one phone: first as a throwaway DSU test, then flashed over the previous build with data kept.

| | |
|---|---|
| Nothing OS | 5.0, C5.0-261127-1550 (Nothing Phone (3) firmware), security patch 2026-12-01 |
| Google base required | DP11.261109.014: bootloader `cloudripper-17.0-17119369`, modem `g5300q-261030-261119-B-16974952` |
| Bootloader | must be unlocked, and stay unlocked |
| SELinux | enforcing |

**Experimental. You can lose your data or end up with a phone that needs reflashing. Back up first.**
The images contain proprietary Nothing and Google software; this is not affiliated with or endorsed by either.

## Install the prebuilt images

Download `system.img.zst`, `system_ext.img.zst` and `product.img.zst` from the latest release into `images/`
next to `flash.py`, then:

```bash
zstd -d --rm images/*.zst
```

```bash
python3 flash.py check
```

```bash
adb reboot bootloader
```

```bash
python3 flash.py update YOUR_SERIAL
```

`flash.py` writes `system_a`, `system_ext_a` and `product_a` only and never wipes. That is enough **only if the phone already runs this port on the December base**.

### Coming from stock

Not exercised with these exact images; it follows how the base was set up on the original phone.

1. Flash Google's [DP11.261109.014 factory image](https://dl.google.com/developers/android/cinnamonbun/images/factory/cheetah_beta-dp11.261109.014-factory-90043436.zip) to slot A with its own `flash-all` (this wipes).
2. Turn off verified boot, or the phone will not accept the modified system: `fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img` (from the same factory zip).
3. Run `flash.py update`, then `fastboot -w`. Nothing OS needs clean data.

Keep the bootloader unlocked. To return to stock, flash the factory image again.

## Build it yourself

```bash
./build.sh ~/nos-build
```

See [docs/WRITEUP.md](docs/WRITEUP.md) for how it works, what was checked and what was not, and
[docs/FILES.md](docs/FILES.md) for every changed file.

## Tests

```bash
python3 -m unittest discover -s tests
```

```bash
tests/review.sh ~/nos-build ~/nos-build/v27
```

## Known gaps

- Tested on a single Pixel 7 Pro, briefly. Battery, payments, long-term stability and much else are untested.
- **eSIM:** after a data wipe the phone is in single-SIM mode, so an eSIM can sit inactive while a physical SIM is in.
- The camera variant (`PortedNothingCamera`) and the Pixel radio/camera/eSIM support files are v27's, not updated.
- No OTA updates. See also [v27's known issues](https://github.com/riffifi/nothing-os5-pixel7/blob/main/KNOWN_ISSUES.md).

## Credits

The hard part, making Nothing OS run on Tensor G2, is **[riffifi](https://github.com/riffifi)'s work**, including the
`dev/nlport` code these images carry. Firmware extraction by [Nothing Archive](https://github.com/spike0en/nothing_archive).
The porting, build pipeline and checks here were done with Claude Code.
