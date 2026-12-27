# OpenTonal

Research notes, source material, and tooling for understanding — and eventually
writing independent software for — the **Tonal 1** digital strength trainer.

The goal is an open control stack that keeps a Tonal usable and programmable
regardless of what happens to the vendor's cloud or subscription: run it offline,
drive the motor with your own resistance logic (auto-adjust, spotter, eccentric,
chains, burnout), and own the hardware you paid for.

This repository is a working archive of what has been gathered so far. It is
research and documentation — there is no OpenTonal control software in here yet.

---

## Why

A Tonal is a ~$4,000–5,000 wall-mounted machine whose core functions are gated
behind the vendor's app, account, and subscription. If the servers go away or the
terms change, an otherwise-working piece of hardware can be reduced to a
paperweight. The premise of this project is that the motor-control primitive — read
load cell, compute desired resistance, command motor torque — is both
well-documented (in Tonal's own patents) and the easy part. The hard part is
getting at that primitive, which is a reverse-engineering job on the device's
Android board and its motor controller.

See [`docs/FEASIBILITY.md`](docs/FEASIBILITY.md) for the honest assessment of what
is easy, what is hard, and where the real risk is.

---

## Tonal 1 vs. Tonal 2

**OpenTonal targets the Tonal 1 only.** Nothing here has been tested on a Tonal 2,
which Tonal announced in January 2025. Specs below are the manufacturer's unless
noted, as of December 2026.

### What changed

| | Tonal 1 | Tonal 2 |
|---|---|---|
| Max resistance | 200 lb (100 lb per arm) | 250 lb (125 lb per arm [2]) |
| Motor controller | Board `501-0100_rev004` on the unit swolectl tested | "Next-generation motor control board" [1]; part number and protocol unknown here |
| Android board | MediaTek SoC, Android 6 | Reported as a different chipset [4]; model and Android version unknown here |
| Cables | Original | "75% stronger" [1] |
| Weight feel | Up to 23% heavier than free weights [1] | True to free weights at 5–30 lb; still about 23% heavier from 31 lb up [1] |
| Smart View (form feedback) | Through a phone camera only [3] | Built-in front camera, a phone, or both; coaching cues are Tonal 2 only [3] |
| Aero workouts | Not available | Yes |
| Audio | Original | Upgraded, with built-in EQ optimization [1] |
| Wi-Fi | 802.11n, 1x1 | 802.11ac, 2x2 MIMO |
| Bluetooth | 4.1 | 5.1 with aptX |

### What stayed the same

- Size: 50.9 in H × 21.5 in W × 5.5 in D, with a 24 in touchscreen
- Chains, Spotter, and Smart Flex weight modes; Drop Sets are on both [1]
- Wall, ceiling, floor-space, and power requirements
- 2-year limited warranty, and a membership required for most features

### What it means for this project

| | Tonal 1 | Tonal 2 |
|---|---|---|
| Direct USB control (`swolectl`) | Works on board `501-0100_rev004`, firmware `5.2.18.0`; other revisions unverified | Unknown and unsupported |
| Jailbreak (`tonal-freedom`) | Confirmed working by its author | Unknown, untested |
| OpenTonal safety presets | Written for this machine | Do not apply |

Do not connect this software to a Tonal 2. Its motor controller is different, so the
protocol, limits, and safety behavior cannot be assumed to match, and it can pull
harder than the ceilings here were designed around.

Sources: unmarked specs are from Tonal's product pages for the
[Tonal 1 (refurbished)](https://tonal.com/products/tonal-1-certified-refurbished) and
[Tonal 2](https://tonal.com/products/tonal-2). Tonal 1 internals and compatibility are
from the vendored [`swolectl`](vendor/swolectl/README.md) and
[`tonal-freedom`](tonal-freedom/README.md) docs.

- [1] [Tonal's Tonal 2 launch post](https://tonal.com/blog/experience-the-future-of-fitness-with-tonal-2) (marketing claims, not independently measured).
- [2] [Trail & Kale review](https://trailandkale.com/tonal-2-home-gym-review/) (sponsored).
- [3] [Tonal Smart View support article](https://knowledge.tonal.com/s/article/Tonal-Smart-View).
- [4] [`tonal-freedom` compatibility table](tonal-freedom/README.md#compatibility).

---

## What's in here

| Path | What it is | Source |
|------|------------|--------|
| `opentonal/` | **Our control layer**: safety presets, resistance-profile builders, and a hardware-free simulator, built on swolectl | This project |
| `vendor/swolectl/` | Vendored community library that drives the motor-controller board directly over USB (AGPL-3.0) | [d4l3k/swolectl](https://github.com/d4l3k/swolectl) |
| `patents/` | Tonal's full US patent portfolio (PDF + extracted text + manifest) | USPTO / Google Patents |
| `docs/` | Our own write-ups: architecture, feasibility, patent map, device model | This project |
| `tonal-freedom/` | Jailbreak guide + boot-image patcher for the Tonal 1 | [sedwardsnowden-hub/tonal-freedom](https://github.com/sedwardsnowden-hub/tonal-freedom) |
| `MagiskScripts/` | The original Magisk boot patcher the jailbreak is built on | [voided404/MagiskScripts](https://github.com/voided404/MagiskScripts) |
| `tools/` | `fetch_patents.py` — the resumable downloader that built `patents/` | This project |
| `Magisk-v27.0.apk` | Magisk root manager, pinned version used by the patcher | [topjohnwu/Magisk](https://github.com/topjohnwu/Magisk) |
| `com.tonal.companion_*.apkm` | Tonal **phone** companion app bundle — Flutter; a cloud/BLE client, *not* where the motor protocol lives (see docs/ARCHITECTURE.md §3) | APKMirror |

The `opentonal/` layer, the `patents/` corpus, the `docs/`, and the `tools/`
downloader are the parts produced here. The jailbreak folders, `vendor/swolectl`,
and the APK/APKM binaries are third-party material collected for reference — see
each folder's own README and `docs/CREDITS.md` for attribution.

### Upstream projects (these keep moving — check them for the latest)

The third-party code here is a **point-in-time snapshot**. The live repos are
actively maintained and will be ahead of what's vendored; go to the source for
the newest protocol notes, fixes, and releases:

- **swolectl** (direct-USB control; what OpenTonal builds on) — https://github.com/d4l3k/swolectl
- **Tonal-Freedom-2** (the parallel Android-service control path) — https://github.com/SedwardSnowdenthe2nd/Tonal-Freedom-2
- **tonal-freedom** (jailbreak guide + boot-image patcher) — https://github.com/sedwardsnowden-hub/tonal-freedom
- **MagiskScripts** (boot patcher the jailbreak builds on) — https://github.com/voided404/MagiskScripts
- **Magisk** (root manager) — https://github.com/topjohnwu/Magisk

The exact vendored commit for swolectl is pinned in
[`vendor/swolectl/UPSTREAM.txt`](vendor/swolectl/UPSTREAM.txt). Full attribution
and licensing is in [`docs/CREDITS.md`](docs/CREDITS.md).

---

## Project status

**Phase: foundation in place; no hardware tested yet.**

The control path is decided: drive the motor-controller board **directly over USB**
using the community `swolectl` library (bypassing Android entirely). The protocol
was already reverse-engineered and published by the community — we build on it
rather than redo it.

- [x] Collect Tonal's patent portfolio and extract the text
- [x] Collect the existing community jailbreak (root + ADB on the Android board)
- [x] Document the control architecture and feasibility from the patents
- [x] Find the published control work (swolectl: direct-USB protocol + library)
- [x] Vendor swolectl and verify its test suite passes
- [x] Build the OpenTonal layer (safety presets + profile builders + simulator), tested
- [ ] Connect to a physical Tonal 1 over USB and confirm the simulator's assumptions
- [ ] Prove the read-telemetry → command-weight loop at light load with a hard clamp
- [ ] Build out resistance-curve logic (eccentric, chains, spotter, drop-set) on real hardware
- [ ] Workout UI / offline app on top

The roadmap is kept in [`docs/ROADMAP.md`](docs/ROADMAP.md).

---

## The 30-second technical picture

From Tonal's patents, the machine is a three-layer compute stack:

1. **Motor Controller Board (MCB)** — an embedded microcontroller running a tight
   PID loop (millisecond-level; the physics loop runs 100 Hz–20 kHz). It closes
   the real-time torque loop: read the load cell (a pulley on a load cell wired as
   a Wheatstone bridge), compare to target torque, adjust motor current. This is
   the safety-critical layer.
2. **Exercise Processing Engine** — an **Android** application (Android 6 on the
   Tonal 1) on an SBC inside the machine. It does not do real-time control; it
   sends high-level setpoints and resistance-profile parameters to the MCB over a
   local bus (USB serial, ~50 Hz telemetry back).
3. **Backend** — the vendor cloud, for history, personalization, and model data.

An OpenTonal stack replaces layers 2 and 3 and speaks to layer 1. Rather than go
through Android, it plugs **USB straight into the MCB** and speaks the board's
CDC ACM protocol — the approach the `swolectl` library takes and documents. See
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Control layer (try it, no hardware)

```bash
uv run --with pytest pytest        # 14 tests, all against the simulator
```

The `opentonal/` package wraps `swolectl` with conservative safety presets,
resistance-profile builders, and a hardware-free **simulator** so the whole
loop (configure → enable → read telemetry) runs with no Tonal attached. See
[`opentonal/README.md`](opentonal/README.md).

---

## Safety

This is the serious part, and it is physical, not legal.

The machine applies up to **~200 lb** of cable tension to a cable clipped to a
human body, mid-repetition. In an OpenTonal stack, **your control loop is the
safety system.** A wrong sign, a dropped load-cell reading, or a stalled loop is
not a crash — it is a dropped or jerked load on someone's spine.

Non-negotiables for any control code written in this project:

- A **hard torque/tension ceiling enforced below your application** (ideally on the
  MCB or in a layer you cannot accidentally bypass), set low during all early work.
- Prototype against the load cell with **light loads only**.
- Treat the **spotter / racking / eccentric** paths as the things to test to
  destruction before trusting them with real weight.
- Preserve the device's existing emergency stop: the patents describe a relay whose
  **default (unpowered) state shorts the motor leads to brake it**, plus a safety
  controller that drops to ESTOP on watchdog timeout, sensor-inconsistency, over-
  temperature, over-voltage, or frame/arm movement. Do not defeat it.

See [`docs/SAFETY.md`](docs/SAFETY.md).

---

## Legal and scope

- The patent PDFs are **public US government documents** (published patents and
  applications), collected here for study. Patents are published specifically so
  that others can read and learn from them. Note that a granted patent is a legal
  monopoly: reading it is fine, but *practicing* its claims may infringe, which is a
  consideration for anyone who later builds and distributes hardware or software.
- Modifying a device you own is the premise here. Doing so may void the warranty and
  breach the vendor's terms of service, can brick the device, and can get the
  account/device banned. Everything here is provided for **educational and research
  purposes**, with **no warranty**. You are responsible for what you do to your own
  machine. See each jailbreak folder's disclaimer.
- This project is **not affiliated with, endorsed by, or connected to Tonal Systems,
  Inc.** "Tonal" is used only to name the hardware being studied.

---

## Reproducing the patent archive

```bash
python3 tools/fetch_patents.py
```

It is resumable and standard-library only: it finds every US document assigned to
Tonal Systems, follows references to pick up granted relatives, downloads each PDF
(Google Patents, falling back to the USPTO), extracts abstract/description/claims to
`patents/text/`, and writes `patents/manifest.csv` with a SHA-256 of every PDF.
