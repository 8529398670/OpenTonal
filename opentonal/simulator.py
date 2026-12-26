"""A hardware-free simulated Tonal motor controller.

This lets the OpenTonal layer (and swolectl itself) be exercised end-to-end with
no device attached: open a controller, see a device announcement carrying a
compatible firmware version, configure a resistance profile, enable it, and read
back telemetry that reflects the commanded weight.

It is a *development aid*, not a model of real motor dynamics. It deliberately
does not simulate force, rep motion, eccentric/chains behavior, or any safety
edge case. It exists so protocol-level and profile-level code can be tested; it
must never stand in for validation against real hardware.

The simulator reuses swolectl's own ``Frame`` encoder and message decoders, so
the bytes it produces are parsed by the same code the real device drives.
"""

from __future__ import annotations

import struct
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

_VENDOR = Path(__file__).resolve().parent.parent / "vendor" / "swolectl" / "src"
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

from swolectl.controller import Controller, SafetyPolicy  # noqa: E402
from swolectl.frame import Frame, FrameStream  # noqa: E402
from swolectl.messages import MessageType, ResistanceProfile, ResistanceState  # noqa: E402

SIMULATED_FIRMWARE = "5.2.18.0"
# payload[:4] reversed spells the firmware version: [0,18,2,5] -> "5.2.18.0".
_FIRMWARE_PREFIX = bytes([0, 18, 2, 5])
_STANDBY_LB = 5.0


@dataclass
class SimState:
    """Shared, inspectable state of the simulated controller."""

    base_lb: float = _STANDBY_LB
    enabled: bool = False
    rep_count: int = 0
    profiles_received: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)


def _telemetry_payload(state: SimState) -> bytes:
    weight = state.base_lb if state.enabled else _STANDBY_LB
    tenths = round(weight * 10) & 0xFFFF
    words = [0] * 25
    words[0] = 10  # control_mode: normal weight mode
    words[1] = tenths  # motor_tension_lb (stand-in: equals applied weight)
    words[2] = tenths  # total_weight_lb
    words[3] = tenths  # base_weight_lb
    words[16] = 0 if state.enabled else 1  # status: bit0==0 means enabled
    words[17] = state.rep_count & 0xFFFF
    return struct.pack("<25H", *words)


class SimulatedTransport:
    """Fake CDC ACM transport that answers like the motor-controller board."""

    def __init__(self, state: SimState) -> None:
        self._state = state
        self._stream = FrameStream()
        self._pending = bytearray()
        self._announced = False
        self._closed = False

    def _frame(self, message_type: int, payload: bytes) -> bytes:
        return Frame(
            message_type=message_type, payload=payload, source=1, destination=7
        ).encode()

    def read(self, size: int = 512) -> bytes:
        if self._closed:
            return b""
        with self._state.lock:
            if not self._announced:
                self._announced = True
                return self._frame(
                    MessageType.DEVICE_ANNOUNCE, _FIRMWARE_PREFIX + b"\x00" * 62
                )
            if self._pending:
                chunk = bytes(self._pending[:size])
                del self._pending[:size]
                return chunk
        time.sleep(0.005)  # pace telemetry; stand-in for ~50 Hz streaming
        if self._closed:
            return b""
        with self._state.lock:
            return self._frame(MessageType.MOTOR_TELEMETRY, _telemetry_payload(self._state))

    def write(self, data: bytes) -> int:
        for frame in self._stream.feed(data):
            self._apply(frame)
        return len(data)

    def _apply(self, frame: Frame) -> None:
        with self._state.lock:
            if frame.message_type == MessageType.RESISTANCE_PROFILE:
                profile = ResistanceProfile.decode(frame.payload)
                self._state.base_lb = profile.base_tenths_lb / 10.0
                self._state.profiles_received += 1
                self._pending += self._frame(MessageType.PROFILE_ECHO, frame.payload)
            elif frame.message_type == MessageType.RESISTANCE_TOGGLE:
                word = int.from_bytes(frame.payload[:2], "little")
                self._state.enabled = word == ResistanceState.ENABLED

    def close(self) -> None:
        self._closed = True


def simulated_controller(
    *, safety: SafetyPolicy | None = None
) -> tuple[Controller, SimState]:
    """Return an unopened swolectl ``Controller`` wired to a fresh simulator.

    Call ``controller.open()`` then wait for the device announcement (e.g.
    ``controller.wait_for(lambda f: f.message_type == MessageType.DEVICE_ANNOUNCE)``)
    so the firmware version is known before issuing motor commands.
    """
    state = SimState()
    controller = Controller(
        port="sim://tonal",
        safety=safety,
        transport_factory=lambda _port: SimulatedTransport(state),
    )
    return controller, state
