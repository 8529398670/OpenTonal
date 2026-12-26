# opentonal (control layer)

A thin, safety-first Python layer on top of **swolectl** (vendored under
`../vendor/swolectl`), which speaks the Tonal 1 motor-controller board's USB
CDC ACM protocol directly — no Android, no cloud, no subscription.

OpenTonal does **not** reimplement the protocol. It adds three things:

| Module | Purpose |
|--------|---------|
| `safety.py` | Conservative, opt-in `SafetyPolicy` presets: `bench_policy()` (default 20 lb ceiling, escapable one-handed) and `enabled_policy(max_lb)`, both hard-capped at the 100 lb/arm ceiling, firmware-gated, disable-on-close. |
| `profiles.py` | `build_profile(pounds, mode, intensity, ceiling)` — delegates to swolectl's verified 0x0013 profile and adds a peak clamp + per-arm/barbell conversion. Only community-verified modes (basic, eccentric, chains, smart-flex, spotter, drop-set). |
| `simulator.py` | `simulated_controller()` — a fake board that speaks swolectl's own frame format, so everything runs and is tested with **no hardware attached**. |

## Try it (no hardware)

```bash
uv run --with pytest pytest        # 14 tests, all against the simulator
```

```python
from opentonal import bench_policy, build_profile
from opentonal.simulator import simulated_controller
from swolectl.messages import MessageType

controller, state = simulated_controller(safety=bench_policy(20.0))
controller.open()
controller.wait_for(lambda f: f.message_type == MessageType.DEVICE_ANNOUNCE)
controller.configure_resistance(build_profile(15.0))
controller.enable_resistance()
print(controller.wait_for_target().applied_resistance_lb)   # ~15.0
controller.close()                                          # disables on close
```

## ⚠️ Nothing here is hardware-validated

Every line runs only against the simulator. The simulator models the *protocol*,
not motor physics or any failure mode. Before this touches a real machine, read
[`../docs/SAFETY.md`](../docs/SAFETY.md): hard ceiling clamped low, light loads,
a physical escape plan, never test alone. swolectl is pinned to board
`501-0100_rev004` / firmware `5.2.18.0`; other hardware is unverified and the
firmware check fails closed.

## Licensing

OpenTonal imports swolectl, which is **AGPL-3.0**. Distributing OpenTonal (or
running it as a network service) brings AGPL-3.0 obligations with it. This is
fine for private/local use; factor it in before publishing.
