# Safety

Read this before writing a single line of control code.

A Tonal applies up to **~200 lb** of cable tension, at up to **90 in/s**, to a cable
clipped to a human body, mid-repetition. In a stock machine the vendor's firmware is
the safety system. In an OpenTonal stack, **your control loop is the safety system.**
A wrong sign, a dropped load-cell read, a stalled loop, or an off-by-one in the
eccentric path is not a software crash — it is a dropped or jerked load on someone's
spine.

Treat this as safety-critical embedded work, not a hobby script.

## Rules for any control code in this project

1. **Hard ceiling, enforced below the app.** A maximum torque / cable-tension limit
   must be enforced in a layer the application cannot accidentally bypass —
   ideally on the MCB or safety controller, not in the same code computing the
   resistance curve. Keep it set *low* during all early work (single-digit to low-
   tens of pounds).
2. **Light loads only while prototyping.** Characterize the load cell and the
   setpoint protocol at weights that cannot hurt anyone or the machine.
3. **Spotter / racking / eccentric are the dangerous paths.** These are exactly the
   paths that *reduce or redirect* load based on sensed motion. Test them to
   destruction — including sensor dropout, stuck values, NaN, loop stall, reversed
   sign — before they ever hold real weight.
4. **Fail toward low tension.** Any error, timeout, or unexpected state should drive
   toward *less* load, never more.
5. **Never defeat the stock emergency stop.** Preserve and, where possible, rely on
   the hardware safety the patents describe (below).

## The stock safety system (preserve it)

From US 10,987,565 and US 10,589,163:

- **Motor-brake relay.** The relay's **default, unpowered state shorts the motor
  phase leads together**, so the motor self-brakes via back-EMF. A continuously
  asserted safety signal is what holds it *open* for normal running. Lose power,
  lose the signal, or trip the safety controller → the leads short and the motor
  brakes. A multi-stage relay (or H-bridge MOSFET bleed) handles the high current.
- **Safety controller** — possibly redundant and possibly separate from the main
  controller — runs consistency/physics checks and enters **ESTOP** on any of:
  watchdog timeout, boot-validation failure, illegal-instruction fault, memory
  loss/corruption, motor position / speed / acceleration inconsistency, the three
  phase currents failing to sum to zero, voltage / current / power / temperature out
  of range, or frame / arm accelerometer movement (mount loosened or arm failed).
- **ESTOP responses**, by severity: disable all motor power; disable the main supply
  while an auxiliary keeps the safety processor alive; clamp torque to a tiny value
  (cited: ~5 lb equivalent); cap cable retraction speed (cited: ~5 in/s).

A consistency check worth stealing: **measured torque at the motor should match the
physics model's prediction from cable speed and tension; if it is lower than
expected, an actuator was probably released** — a cheap way to detect "user let go."

## Testing posture

- Bench the motor/cable with the ceiling clamped low and a dummy load before any
  human load.
- Add fault injection to the harness from day one (drop reads, freeze values, inject
  NaN/garbage, stall the loop) and assert the system always ends at low tension.
- Keep a physical kill within reach during every test with real weight.
