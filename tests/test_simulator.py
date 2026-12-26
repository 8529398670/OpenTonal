"""End-to-end tests against the hardware-free simulator."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from opentonal import bench_policy, build_profile
from opentonal.profiles import ResistanceMode
from opentonal.safety import PER_ARM_CEILING_LB, enabled_policy
from opentonal.simulator import simulated_controller

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "vendor" / "swolectl" / "src"))
from swolectl.controller import SafetyError  # noqa: E402
from swolectl.messages import MessageType  # noqa: E402


def _opened(safety):
    controller, state = simulated_controller(safety=safety)
    controller.open()
    # wait for the announcement so firmware is known before motor commands
    controller.wait_for(
        lambda f: f.message_type == MessageType.DEVICE_ANNOUNCE, timeout=2.0
    )
    return controller, state


def test_announcement_reports_compatible_firmware():
    controller, _ = _opened(bench_policy())
    try:
        assert controller.require_compatible_firmware() == "5.2.18.0"
    finally:
        controller.close()


def test_configure_and_enable_reflected_in_telemetry():
    controller, state = _opened(bench_policy(20.0))
    try:
        controller.configure_resistance(build_profile(15.0))
        controller.enable_resistance()
        telemetry = controller.wait_for_target(tolerance_lb=0.5, timeout=2.0)
        assert telemetry.device_enabled is True
        assert telemetry.applied_resistance_lb == pytest.approx(15.0, abs=0.5)
        assert state.enabled is True
    finally:
        controller.close()


def test_disabled_standby_weight():
    controller, state = _opened(bench_policy())
    try:
        controller.configure_resistance(build_profile(18.0))
        # not enabled yet -> standby
        tele = controller.wait_for(
            lambda f: f.message_type == MessageType.MOTOR_TELEMETRY, timeout=2.0
        )
        from swolectl.messages import MotorTelemetry

        assert MotorTelemetry.decode(tele.payload).device_enabled is False
    finally:
        controller.close()


def test_safety_policy_blocks_over_ceiling_command():
    # bench policy caps at 20 lb; a 40 lb profile must be refused by swolectl.
    controller, _ = _opened(bench_policy(20.0))
    try:
        with pytest.raises(SafetyError):
            controller.set_resistance(40.0)
    finally:
        controller.close()


def test_default_policy_refuses_motor_commands():
    # No safety passed -> swolectl default has allow_motor_commands=False.
    controller, _ = _opened(safety=None)
    try:
        with pytest.raises(SafetyError):
            controller.set_resistance(10.0)
    finally:
        controller.close()


def test_enabled_policy_bounds():
    with pytest.raises(ValueError):
        enabled_policy(PER_ARM_CEILING_LB + 10)


def test_eccentric_profile_round_trips_through_sim():
    controller, state = _opened(enabled_policy(80.0))
    try:
        controller.configure_resistance(
            build_profile(40.0, ResistanceMode.ECCENTRIC, intensity_percent=25.0)
        )
        controller.enable_resistance()
        controller.wait_for_target(tolerance_lb=0.5, timeout=2.0)
        assert state.profiles_received >= 1
        assert state.base_lb == pytest.approx(40.0, abs=0.1)
    finally:
        controller.close()
