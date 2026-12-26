# Roadmap

Reordered after discovering the published community control work. The protocol is
no longer the bottleneck; **hardware validation** is. Ordered by dependency.

## Phase 0 — Research & archive  ✅

- [x] Collect Tonal's US patent portfolio; extract text (`patents/`, `tools/`).
- [x] Collect the community jailbreak (`tonal-freedom/`, `MagiskScripts/`).
- [x] Document control architecture, feasibility, safety from the patents (`docs/`).

## Phase 1 — Adopt the published control path  ✅

- [x] Find the published direct-USB work: `swolectl` (protocol spec + library).
- [x] Vendor `swolectl` (`vendor/swolectl`, AGPL-3.0); run its tests (39 pass).
- [x] Build the `opentonal/` layer on top: conservative `SafetyPolicy` presets,
      resistance-profile builders with a peak clamp, and a hardware-free simulator.
- [x] Test the layer end-to-end against the simulator (14 pass).

## Phase 2 — Hardware bring-up (needs a physical Tonal)  ← the real gate now

- [ ] Open the machine, connect USB to the MCB (see `vendor/swolectl` README for
      the hardware setup and the power-on ordering gotcha).
- [ ] Confirm the unit is board `501-0100_rev004` / firmware `5.2.18.0`; if not,
      **stop** — the protocol spec and safety bounds are unverified for other revs.
- [ ] With `swolectl`'s receive-only mode, confirm telemetry decodes sanely
      (weights, positions, reps) against the simulator's assumptions.
- [ ] Verify the OpenTonal simulator matches reality; fix any divergence.

## Phase 3 — Prove the control loop at light load

- [ ] With `bench_policy()` (≤20 lb, escapable one-handed) and a physical escape
      plan: configure → enable → confirm commanded weight appears in telemetry →
      disable. Dozens of clean cycles. See `docs/SAFETY.md`.
- [ ] Exercise the e-stop / disable-on-close path deliberately.
- [ ] Characterize the "control ownership" handle-vs-app issue the Tonal-Freedom-2
      writeup flagged, on our unit (decisive test: ignore the handle button, press
      it, see if weight still changes).

## Phase 4 — Resistance logic on real hardware

- [ ] Validate each `build_profile` mode on the machine, light-first: eccentric,
      chains, smart-flex, spotter, drop-set. Confirm telemetry contributions.
- [ ] Raise ceilings only as each path is proven (`enabled_policy`).
- [ ] A telemetry-driven workout runner (rep counting, rest timers, auto-disable).

## Phase 5 — Usable offline app

- [ ] On-device or external UI that runs workouts with no cloud dependency.
- [ ] Workout authoring; local history; optional export.

## Non-goals (for now)

- Reflashing or reverse-engineering MCB firmware.
- Driving an unverified board/firmware revision.
- The ROM-curve modes 1–3 / 5–8 (unestablished safety bounds).
- Any control path that defeats the board's own safety behavior.
