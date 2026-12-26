# Tonal 1 control architecture (reverse-engineered from patents)

Everything in this document is drawn from Tonal's own published patents, chiefly
US 10,661,112 (*Digital strength training*, the foundational spec), US 11,745,039
and US 12,179,055 (*Assisted racking of digital resistance*), US 10,987,565 and
US 10,589,163 (safety / emergency stop), US 12,714,911 (*Condition detection*,
which lays out the compute stack), and US 12,569,709 (*Dual motor exercise
machine*). Citations below are to patent numbers; the extracted text is in
`patents/text/<number>.txt`.

> This is a model of the *stock* machine. It tells us what an OpenTonal stack must
> produce and what it must talk to. It is not yet confirmed against a physical unit.

---

## 1. Mechanical / electrical primitive

The resistance is produced by a motor, not a weight stack:

- A **3-phase BLDC permanent-magnet motor** (out-runner, 26 poles, low-speed /
  high-torque), max torque ≥ 60 N·m, max speed ≥ 300 RPM. An AC induction motor is
  described as an alternative. (US 10,661,112; US 10,589,163)
- Motor → sprocket → **toothed timing belt** → spool; cable (steel/nylon/polyester/
  kevlar) wraps the spool and ends in the actuator/handle. (US 10,661,112)
- **Tension sensing:** the belt-tensioning pulley is mounted on a **load cell**. Motor
  torque becomes belt force, which excites the load cell. The load cell output is
  wired in a **Wheatstone bridge**; the bridge output (optionally through an op-amp)
  is read by an ADC. That reading *is* the torque/weight measurement. Calibrated by
  hanging known weights and interpolating linearly. (US 10,661,112; US 11,745,039)
- **Position sensing:** a rotary encoder on the motor, plus a back-EMF position
  estimator for high speed; the two are fused (the estimator fails at low speed, the
  encoder can slip). Position → velocity → acceleration. (US 10,661,112)
- **Drive:** a six-transistor H-bridge driven by six PWM signals; phase currents and
  phase voltages measured via ADCs (two of three phases suffice since they sum to
  zero). PWMs modulated at **20 kHz**. (US 10,661,112; US 12,714,911)
- Dual-motor variants (one motor per arm) exist and are **individually
  controllable**; a single MCU can run both control loops to avoid inter-processor
  latency. (US 12,569,709)
- Power envelope: the supply can provide up to **~200 lb** of resistance at up to
  **90 in/s**; a 60 V-class DC bus (safe window cited as 48–60 V). An energy-storage
  device can be discharged to exceed instantaneous supply torque. (US 10,792,539)

### The core loop

> read load cell (Wheatstone bridge → ADC) → compare to **target torque** →
> adjust **target current** → PWM the H-bridge

A **PID loop** does the compare/adjust. "Target torque" and "target weight" are
interchangeable (torque = weight × spool radius, scaled by sprocket ratio). The
physics loop that shapes *feel* runs between **100 Hz and 20 kHz**; tension is
typically sampled every 10 ms (100 Hz). (US 10,661,112)

---

## 2. The "filter": where resistance behavior lives

Tonal's term for the equations that drive the motor is a **filter**. This is the
whole trick, and it is exactly the layer OpenTonal would reimplement:

- **Constant Torque Filter** — motor holds a fixed torque `m·g·r`; user feels a
  constant tension. Also called "no cheat" / "momentum-free" mode.
- **Weight Stack Filter** — models a real stack with momentum and gravity: measure
  acceleration, adjust torque so `F = m·(g + max(0,a))`. Lets the user bank kinetic
  energy like a real stack.
- **Variable Strength Curves (VSC)** — resistance as a function of range-of-motion
  position and direction (concentric vs eccentric phase). Enables:
  - **Eccentric / concentric loading** — near-instantaneous mass change at the top of
    the rep so the lowering phase is heavier (or lighter) than the lifting phase.
  - **Chains / moderated mass change** — resistance ramps with position.
  - **Spotter / assistance** — when the user stalls (velocity below threshold), mass
    ramps down over ~2 s toward a floor (e.g. 60% of start) until they move again.
  - **Burnout / escalation ("ladders")** — peak mass changes rep-to-rep across a set.
- **Dynamic Resistance** = the umbrella term for mass varying across ROM, across
  phases, across reps, plus spotting and stuck-detection.

All of the "fun" logic the project wants to write is *filter* logic sitting on top
of the core torque loop. (US 10,661,112; US 11,745,039)

---

## 3. The compute stack (what OpenTonal talks to)

US 12,714,911 (*Condition detection*) and US 11,745,039 (FIG. 36) describe a
layered stack. Bottom to top:

```
Actuators / accessories   handles, bar, smart mat; IMUs, buttons, force sensors
        │  BLE / USB / RF   (Accessories Engine — "BLE Central plugin")
        ▼
Motor Controller Board    embedded MCU(s); PID torque loop @ ms level; reads load
  (MCB)                    cell, encoders, phase currents/voltages; executes the
        │                  resistance profile; reports telemetry
        │  USB serial, telemetry periodically @ ~50 Hz
        ▼
Exercise Processing        ANDROID app on an SBC in the machine (Android 6 on
  Engine                   Tonal 1). NOT real-time. Chooses the strength curve,
        │                  computes profile parameters, sends setpoints/mode to the
        │  network          MCB at set start / during / end. Owns UI, display, media.
        ▼
Backend (vendor cloud)     history, personalization, expected-behavior models;
                           "implemented on Amazon EC2". Optional remote monitoring.
```

Key facts for the project:

- **The real-time loop is on the MCB, not on Android.** Android sends *what* to do
  (which curve, what parameters, which mode — e.g. "spotter mode", "assisted
  racking"); the MCB closes the fast loop and can react within ~1 ms (e.g. drop
  weight the instant cable speed falls below target). (US 11,745,039; US 12,453,883)
- **The link is a local bus, described as USB serial**, with the MCB pushing sensor
  telemetry up at ~50 Hz. (US 12,714,911)
- Android is explicitly named as the on-device OS and "exercise processing engine"
  across many patents. The Tonal 1 board is **Android 6** (per the community
  jailbreak). That is old enough that the setpoint interface is very unlikely to be
  cryptographically authenticated end-to-end — but that is an assumption to confirm,
  not a fact. (US 11,745,039; US 12,714,911; US 12,453,883)

### Update: the protocol is already published — OpenTonal takes the direct-USB path

The reverse engineering below is **largely already done by the community**, by two
independent routes that cross-validate (both encode the resistance profile as
message type `0x13`/19):

- **`swolectl`** (`vendor/swolectl`) talks to the **MCB directly over USB CDC ACM**,
  bypassing Android entirely: VID:PID `1cbe:00a1`, `/dev/ttyACM*`, raw 115200 8N1,
  a 16-byte framed protocol with a CRC-16/BUYPASS, documented field-by-field in
  `vendor/swolectl/docs/protocol.md` with Verified/Inferred/Unknown labels. Pinned
  to board `501-0100_rev004` / MC firmware `5.2.18.0`.
- **Tonal-Freedom-2** drives the MCB *through Android* via an exported system
  service (`com.riptlabs.mcb` → `IRiptMcbService.messageSend(json)`, no root).

**OpenTonal builds on `swolectl`** (the direct-USB path): plug USB into the MCB and
speak its protocol — no Android, no kiosk, no cloud. Our `opentonal/` layer adds a
conservative `SafetyPolicy`, resistance-profile builders, and a hardware-free
simulator on top. The two routes below remain of historical interest (and would be
the fallback for an unsupported board/firmware), but are no longer the plan.

### Two ways in (the original reverse-engineering routes, now superseded)

1. **Decompile the *on-device* app + native libs.** The app running on the machine's
   SBC — not the phone companion — contains the code that frames and sends setpoints
   to the MCB. Find the service / HAL / JNI / serial lib that talks to the controller
   and either call it or mimic its framing. This app is obtained by pulling the
   installed APKs and `.so`s (and relevant `/system` bits) off the board over ADB,
   which means it comes **after** the jailbreak (Phase 1). *Fastest route.*
2. **Sniff the Android↔MCB bus** during a stock workout and rebuild the protocol
   from captures. Slower, but works even if the lib is obfuscated or the MCB expects
   checksummed/signed frames.

> **The phone companion APK is not the motor-control target.** Inspection of
> `com.tonal.companion` 7.4.0 shows a Flutter app whose native libraries are all UI,
> video (ffmpeg), AR (ARCore/filament), camera pose/form (MediaPipe/OpenCV), live
> video (WebRTC), and crash reporting (Sentry) — **no serial, USB, or motor-control
> code**. It is a cloud/BLE phone client. It is worth decompiling for a *different*
> target: the **BLE accessory protocol** (smart handles, weight on/off button) and
> the **cloud API / workout data models** — not the Android↔MCB link.

If the setpoint interface is not authenticated, OpenTonal can drive the MCB
directly. If the MCB validates signed commands, the job becomes firmware reverse
engineering — a much longer slog.

---

## 4. Safety subsystem (must be preserved, see docs/SAFETY.md)

- **Motor-brake relay:** default (unpowered) state **shorts the motor phase leads
  together**, so back-EMF brakes the motor. A safety signal holds the relay open
  during normal operation; de-asserting it (or losing power) brakes. Multi-stage
  relay / H-bridge MOSFET bleed handles the high current. (US 10,987,565)
- **Safety controller** (possibly redundant, possibly separate from the main
  controller) runs a physics/consistency model and drops to **ESTOP** on: watchdog
  timeout, boot-validation failure, illegal-instruction fault, memory corruption,
  motor position/speed/accel inconsistency, phase currents not summing to zero,
  current/voltage/power/temperature out of range, or frame/arm accelerometer
  movement (mount came loose / arm failed). ESTOP can cut motor power, drop to a
  ~5 lb tension ceiling, and/or cap retraction speed to ~5 in/s. (US 10,589,163;
  US 10,987,565)

---

## 5. Open questions to resolve against a physical unit

- Exact MCB part / MCU family and the physical bus (confirm it is USB-serial; what
  framing / baud).
- The setpoint protocol: message format, whether there is a checksum/CRC or
  signature, what the mode and profile-parameter fields look like.
- Whether the hard torque ceiling can be asserted on the MCB independently of
  Android (it should be able to — the safety controller is described as separate).
- Android version/build specifics and how the kiosk app binds to the serial device.
- Single- vs dual-motor on the specific unit, and SoC (the jailbreak notes MediaTek
  on the Tonal 1).
