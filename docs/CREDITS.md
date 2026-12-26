# Credits & sources

OpenTonal is an archive built on other people's work. Attribution for the
third-party material collected here:

## Jailbreak / root

- **`MagiskScripts/`** — the original boot-image Magisk patcher for the Tonal, by
  **voided404**: https://github.com/voided404/MagiskScripts
- **`tonal-freedom/`** — jailbreak guide and patcher that builds on the above, by
  **sedwardsnowden-hub**: https://github.com/sedwardsnowden-hub/tonal-freedom
- **Magisk** (`Magisk-v27.0.apk`) — root manager by **topjohnwu**:
  https://github.com/topjohnwu/Magisk (v27.0 pinned by the patcher)
- **mtkclient** — MediaTek flashing/backup tool by **bkerler**, used for partition
  backup and flashing: https://github.com/bkerler/mtkclient
- **TextLauncher** — minimal Android launcher by **ademar111190**, installed to
  replace the kiosk: https://github.com/ademar111190/TextLauncher
- The **r/tonalgym** community: https://www.reddit.com/r/tonalgym/

> The nested `.git` directories from the cloned jailbreak repos were removed so the
> files track cleanly inside this single archive. Upstream commits captured at
> collection time:
> - `MagiskScripts` @ `2a6878e` — https://github.com/voided404/MagiskScripts
> - `tonal-freedom` @ `1aee029` — https://github.com/sedwardsnowden-hub/tonal-freedom
>
> The upstream URLs above are the canonical sources; prefer them for the latest
> versions.

## Companion app

- **`com.tonal.companion_*.apkm`** — the Tonal **phone** companion app bundle, as
  distributed on APKMirror. Version 7.4.0 (build 3003671). A Flutter app; its native
  libraries are UI / video (ffmpeg) / AR (ARCore, filament) / camera pose (MediaPipe,
  OpenCV) / WebRTC / Sentry — **no motor-control, serial, or USB code**. Archived as
  a secondary target (BLE accessory protocol, cloud API), not for the Android↔MCB
  link. Vendor binary; not ours, not redistributable as our own.

## Control library

- **`vendor/swolectl`** — unofficial Python library that drives the Tonal 1
  motor-controller board directly over USB CDC ACM, by **d4l3k**:
  https://github.com/d4l3k/swolectl — **AGPL-3.0**. Vendored (flattened; upstream
  commit recorded in `vendor/swolectl/UPSTREAM.txt`). The `opentonal/` layer
  imports it, so distributing OpenTonal carries AGPL-3.0 obligations. Includes a
  field-documented protocol spec (`docs/protocol.md`).
- **`SedwardSnowdenthe2nd/Tonal-Freedom-2`** — a parallel, Android-side control
  approach (exported `com.riptlabs.mcb` service, no root) plus a reference app:
  https://github.com/SedwardSnowdenthe2nd/Tonal-Freedom-2 — not vendored here; we
  took the direct-USB route. Cross-validates swolectl's protocol (both use profile
  message type `0x13`).

## Patents

- All documents in `patents/` are **public US patents and published applications**
  assigned to **Tonal Systems, Inc.**, retrieved from Google Patents and the USPTO
  Patent Public Search (`image-ppubs.uspto.gov`). Government publications. See
  `patents/manifest.csv` for the full list with dates and SHA-256 hashes, and
  `docs/PATENTS.md` for an annotated map.

## This project

- `tools/fetch_patents.py`, the `docs/` write-ups, and this archive's organization
  are the original parts produced here.

## Disclaimer

Not affiliated with, endorsed by, or connected to Tonal Systems, Inc. "Tonal" names
the hardware under study. All third-party trademarks belong to their owners.
