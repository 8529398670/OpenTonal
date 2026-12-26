"""Conservative SafetyPolicy presets for OpenTonal.

These wrap swolectl's own fail-closed ``SafetyPolicy`` (motor commands off by
default, resistance bounded and finite, firmware verified, resistance disabled
on close). OpenTonal's contribution is *opinionated low ceilings* for early,
hardware-attached work and an explicit per-arm cap drawn from the community
findings.

Rationale for the numbers:
- The machine can apply up to ~200 lb of cable tension (per Tonal's patents,
  e.g. US 10,792,539), and the published control writeups cap at 100 lb per arm
  (200 lb combined on a barbell). See docs/ARCHITECTURE.md and docs/SAFETY.md.
- Early bring-up and any new control path must be proven at a weight light
  enough to escape one-handed. 20 lb is a deliberately low default.

Picking a policy with ``allow_motor_commands=True`` is an explicit, auditable
act. Keep the default (commands disabled) until you are at a bench with a
physical escape plan.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Import the vendored swolectl without requiring installation.
_VENDOR = Path(__file__).resolve().parent.parent / "vendor" / "swolectl" / "src"
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

from swolectl.controller import SafetyPolicy  # noqa: E402

# The per-arm ceiling reported by the community control writeups. A barbell /
# combined figure is twice this. OpenTonal never configures a single motor
# above this, regardless of mode or modifier.
PER_ARM_CEILING_LB = 100.0

# Deliberately low default for bench / bring-up work: escapable one-handed.
DEFAULT_BENCH_CEILING_LB = 20.0


def bench_policy(max_resistance_lb: float = DEFAULT_BENCH_CEILING_LB) -> SafetyPolicy:
    """A permissive-enough policy for *supervised, light-load* bench work.

    Motor commands are enabled but the ceiling is clamped low (default 20 lb)
    and hard-limited to the per-arm ceiling. Firmware verification stays on.
    """
    ceiling = min(float(max_resistance_lb), PER_ARM_CEILING_LB)
    return SafetyPolicy(
        allow_motor_commands=True,
        minimum_resistance_lb=5.0,
        maximum_resistance_lb=ceiling,
        disable_on_close=True,
    )


def enabled_policy(max_resistance_lb: float) -> SafetyPolicy:
    """A policy for a caller who explicitly chooses a higher ceiling.

    Still hard-limited to the per-arm ceiling and still firmware-gated. Use this
    only once a control path has been proven reliable at lighter loads.
    """
    if not 5.0 <= max_resistance_lb <= PER_ARM_CEILING_LB:
        raise ValueError(
            f"max_resistance_lb must be within [5.0, {PER_ARM_CEILING_LB}]"
        )
    return SafetyPolicy(
        allow_motor_commands=True,
        minimum_resistance_lb=5.0,
        maximum_resistance_lb=float(max_resistance_lb),
        disable_on_close=True,
    )
