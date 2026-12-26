# Feasibility assessment

The honest version of "can we do this?"

## Short answer

Yes — and more so than first thought. The "hard part" was talking to the motor, and
**the community already solved it and published the work.** The `swolectl` library
(vendored) drives the motor-controller board **directly over USB CDC ACM**, with a
field-documented protocol spec. OpenTonal builds on it; we are not reverse
engineering a protocol from scratch.

> Update: the analysis below was written before we found the published control
> work. It stands as the honest picture of the problem *in general*; in practice
> the direct-USB route (swolectl) short-circuits most of it. See
> `docs/ARCHITECTURE.md` §"the protocol is already published".

## Why the control logic is the easy part

The primitive is small and fully documented in Tonal's patents (see
`docs/ARCHITECTURE.md`):

> read load cell → compute desired resistance → command motor torque

Auto-adjust, spotter, eccentric, chains, and burnout are all just
resistance-vs-(position, velocity, rep) curves sitting on top of that primitive.
Trivial-to-moderate code once you can issue setpoints. Tonal calls these curves
"filters" and spells out the math.

## Why getting at the primitive is the hard part

There are two layers between "I have root" and "I am commanding torque":

1. **Where the loop lives.** The real-time torque loop runs on a dedicated **motor
   controller board (MCB)**, not on Android. It cannot safely run on Android 6. The
   Android side sends high-level setpoints ("hold 60 lb, eccentric +20%") to the MCB
   over a local bus (described as USB serial). So OpenTonal does not PWM the motor —
   it speaks to the MCB.

2. **The protocol.** This is the reverse-engineering job, via either of:
   - **Decompile the stock app + native libs** — the Rosetta stone; it already
     contains the exact code that formats and sends setpoints. Find the
     service/HAL/JNI lib that talks to the MCB; call it or mimic its framing.
     Fastest route.
   - **Sniff the Android↔MCB bus** during a stock workout and rebuild the protocol
     from captures. Slower; works even if the lib is obfuscated or the MCB expects
     signed/checksummed frames.

## The fork in the road — resolved

The open question was whether the setpoint interface is authenticated. The answer,
from the published work: **no.** The MCB accepts framed commands over USB with a
CRC (integrity, not authentication) and no signing — `swolectl` drives it directly.
The resistance profile is a verified 24-byte message (`0x0013`); enable/disable is
`0x1028`; telemetry streams at ~50 Hz (`0x1024`). The firmware is pinned/known
(`5.2.18.0` on board `501-0100_rev004`), and `swolectl` fails closed on anything
else.

The remaining uncertainty is not "can we talk to it" but "is *our* unit the same
board/firmware revision" — confirmed only by connecting to the physical machine.

## The real caution

It is not legal, it is physical. ~200 lb on a cable clipped to a body, mid-rep. The
control loop *is* the safety system. Prototype against the load cell with light
loads and a hard torque ceiling enforced *below* the app, and test the spotter /
racking logic to death before trusting it. See `docs/SAFETY.md`.

## Net

Rooting gets you onto the board (the community jailbreak in `tonal-freedom/` already
does this). The project proper is:

1. decompile the stock app to learn the MCB protocol,
2. wrap it in a control primitive with a hard safety clamp,
3. write the fun curve logic on top.

Step 1 is where the time goes.
