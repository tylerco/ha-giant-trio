"""Giant Home "Trio lamp (RGBW)" BLE protocol (HYD00-02TRIO).

Derived from the Giant Home Android app (com.haoyida.hdylight 1.4.5),
class com.haoyida.hdylight.util.BleTrioDataUtil. Pure functions, no I/O.

Frame: 0x1D <cmd> <p1..p6> <channel> 0xD1   (10 bytes; 0xFF = unused)
GATT:  service FFF0, write FFF3, notify FFF4. No pairing/bonding.
"""
from __future__ import annotations

import datetime as _dt

SERVICE_UUID = "0000fff0-0000-1000-8000-00805f9b34fb"
WRITE_UUID = "0000fff3-0000-1000-8000-00805f9b34fb"
NOTIFY_UUID = "0000fff4-0000-1000-8000-00805f9b34fb"

# channel byte ("lightType" in the app)
CH_SIDE = 0x00   # RGB side strip (segmentable)
CH_UPPER = 0x01  # RGBW upper ripple light
CH_ALL = 0x02    # master power
CH_LOWER = 0x80  # white reading light, brightness only

HEAD, TAIL, NA = 0x1D, 0xD1, 0xFF

CMD_BRIGHTNESS = 0x01
CMD_SPEED = 0x02
CMD_MODE = 0x03
CMD_POWER = 0x04
CMD_COLOR = 0x05
CMD_LINE_SEQ = 0x09
CMD_TIME_SYNC = 0x0B
CMD_RESET = 0x0C  # factory reset - deliberately not exposed
CMD_SEGMENTED = 0x0D
CMD_SEG_BRIGHTNESS = 0x0E
CMD_SEG_COLOR = 0x0F
CMD_GRADIENT = 0x10
CMD_MOTOR_SPEED = 0x14
CMD_STATE = 0x15

COLOR_RGB = 1
COLOR_WHITE = 2  # upper light only; white level 0-100 in the "red" slot


def _frame(cmd: int, p: list[int], channel: int) -> bytes:
    p = (list(p) + [NA] * 6)[:6]
    return bytes([HEAD, cmd & 0xFF, *(x & 0xFF for x in p), channel & 0xFF, TAIL])


def power(on: bool, channel: int = CH_ALL) -> bytes:
    return _frame(CMD_POWER, [0, 0x0F if on else 0x00], channel)


def brightness(pct: int, channel: int) -> bytes:
    """pct 0-100 (app slider range)."""
    return _frame(CMD_BRIGHTNESS, [0, max(0, min(100, int(pct)))], channel)


def rgb(r: int, g: int, b: int, channel: int) -> bytes:
    return _frame(CMD_COLOR, [COLOR_RGB, r, g, b], channel)


def white(level_pct: int, channel: int = CH_UPPER) -> bytes:
    return _frame(CMD_COLOR, [COLOR_WHITE, max(0, min(100, int(level_pct))), 255, 255], channel)


def side_unsegmented() -> bytes:
    return _frame(CMD_SEGMENTED, [0], CH_SIDE)


def state_query() -> bytes:
    return _frame(CMD_STATE, [1], CH_ALL)


def time_sync(now: _dt.datetime | None = None) -> bytes:
    """9-byte time sync the app sends right after connecting."""
    now = now or _dt.datetime.now()
    java_dow = (now.isoweekday() % 7) + 1  # Java Calendar: Sun=1..Sat=7
    return bytes([HEAD, CMD_TIME_SYNC, 1, now.hour, now.minute, now.second, java_dow, NA, TAIL])


def parse_state(data: bytes) -> dict | None:
    """Parse a 0x15 state notification -> {'all','upper','side','lower'} bools."""
    if len(data) < 10 or data[1] != CMD_STATE or data[2] != 2:
        return None
    f = lambda v: None if v not in (0x00, 0x0F) else v == 0x0F  # noqa: E731
    return {"all": f(data[3]), "upper": f(data[4]), "side": f(data[5]), "lower": f(data[6])}


# --- scenes / effects / custom (from TrioSceneViewModel, TrioColorViewModel, TrioMusicViewModel) ---

def mode(value: int, channel: int) -> bytes:
    """Built-in scene. `value` is the app's 16-bit scene code: type = hi byte, model = lo byte."""
    return _frame(CMD_MODE, [(value >> 8) & 0xFF, value & 0xFF], channel)


def speed(pct: int, channel: int) -> bytes:
    """Effect speed 0-100 (scene page slider)."""
    return _frame(CMD_SPEED, [max(0, min(100, int(pct)))], channel)


def motor_speed(pct: int) -> bytes:
    """Upper ripple motor. App maps slider 0-9 -> 0 (stopped), else 11 - pct//10 (1 fastest)."""
    pct = max(0, min(100, int(pct)))
    v = 0 if pct < 10 else 11 - int(pct / 100 * 10)
    return _frame(CMD_MOTOR_SPEED, [v], CH_UPPER)


def segmented(on: bool) -> bytes:
    """Side strip: 1 = per-segment colours, 0 = whole strip."""
    return _frame(CMD_SEGMENTED, [1 if on else 0], CH_SIDE)


def segment_color(index: int, r: int, g: int, b: int) -> bytes:
    """Side segment 1-4 colour."""
    return _frame(CMD_SEG_COLOR, [index, r, g, b], CH_SIDE)


def segment_brightness(index: int, pct: int) -> bytes:
    return _frame(CMD_SEG_BRIGHTNESS, [index, max(0, min(100, int(pct)))], CH_SIDE)


def gradient(on: bool) -> bytes:
    """Side segment blending. App sends 0 when gradient is switched ON, 1 when OFF (sic)."""
    return _frame(CMD_GRADIENT, [0 if on else 1], CH_SIDE)


MIC_MODES = (0, 3, 4, 5, 6, 7)  # app music page index 0..5 -> model; wire byte = model + 1


def mic_mode(index: int) -> bytes:
    """Lamp's built-in-mic music effect, index 0-5."""
    return _frame(0x06, [MIC_MODES[index] + 1], CH_SIDE)


def line_sequence(order: str = "RGB", channel: int = CH_SIDE) -> bytes:
    order = order.upper()
    v = {"RGB": 1, "RBG": 2, "BRG": 3, "BGR": 4, "GRB": 5, "GBR": 6}[order]
    return _frame(CMD_LINE_SEQ, [v], channel)
