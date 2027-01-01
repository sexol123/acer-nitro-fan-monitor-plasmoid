#!/usr/bin/env python3
"""Bounded local control API for the Acer Nitro hwmon driver."""

import grp
import json
import os
from pathlib import Path
import signal
import socket
import time

SOCKET_PATH = "/run/acer-nitro-fan-monitor/control.sock"
MIN_PERCENT = 20
LOW_SPEED_MIN_PERCENT = 0
MAX_PERCENT = 100
LOW_SPEED_SAFETY_C = 70
SMART_WARNING_C = 72
SMART_TURBO_C = 82
stop_requested = False


def request_stop(_signum, _frame):
    global stop_requested
    stop_requested = True


def find_hwmon(root="/sys/class/hwmon"):
    matches = []
    for name_file in Path(root).glob("hwmon*/name"):
        try:
            if name_file.read_text().strip() == "acer_nitro_ec":
                candidate = name_file.parent
                if all((candidate / file).exists() for file in
                       ("fan1_input", "fan2_input", "pwm1", "pwm2", "pwm1_enable", "pwm2_enable")):
                    matches.append(candidate)
        except OSError:
            continue
    if len(matches) > 1:
        # The read-only acer-nitro-ec driver registers the same chip name;
        # only the control driver's platform device is writable by design.
        control = []
        for m in matches:
            try:
                if (m / "device").resolve().name == "acer-nitro-ec-control":
                    control.append(m)
            except OSError:
                continue
        if len(control) == 1:
            matches = control
    if len(matches) != 1:
        raise RuntimeError("Acer Nitro control hwmon is missing or ambiguous")
    return matches[0]


def write_value(path, value):
    with open(path, "w", encoding="ascii") as stream:
        stream.write(str(value))


def set_mode(hwmon, mode):
    mapping = {"factory": 2, "manual": 1, "turbo": 0}
    if mode not in mapping:
        raise ValueError("unsupported fan mode")
    raw = mapping[mode]
    try:
        write_value(hwmon / "pwm1_enable", raw)
        write_value(hwmon / "pwm2_enable", raw)
        if mode == "manual":
            set_speed(hwmon, "cpu", MIN_PERCENT)
            set_speed(hwmon, "gpu", MIN_PERCENT)
    except OSError:
        for channel in (1, 2):
            try:
                write_value(hwmon / f"pwm{channel}_enable", 2)
            except OSError:
                pass
        raise


def read_fan_temperatures(hwmon):
    temps = {}
    for fan, channel in (("cpu", 1), ("gpu", 2)):
        try:
            value = int((hwmon / f"temp{channel}_input").read_text().strip()) / 1000
            temps[fan] = value if 20 <= value <= 120 else None
        except (OSError, ValueError):
            temps[fan] = None
    return temps


def low_speed_unsafe_reason(hwmon):
    temps = read_fan_temperatures(hwmon)
    cpu_temp = temps["cpu"]
    gpu_temp = temps["gpu"]
    if cpu_temp is None or gpu_temp is None:
        return f"temperature sensor unavailable (safety limit {LOW_SPEED_SAFETY_C}°C)"
    if cpu_temp >= LOW_SPEED_SAFETY_C or gpu_temp >= LOW_SPEED_SAFETY_C:
        return f"temperature reached {max(cpu_temp, gpu_temp):.0f}°C (safety limit {LOW_SPEED_SAFETY_C}°C)"
    return ""


def set_speed(hwmon, fan, percent, allow_low_speed=False):
    if fan not in ("cpu", "gpu"):
        raise ValueError("fan must be cpu or gpu")
    min_percent = LOW_SPEED_MIN_PERCENT if allow_low_speed else MIN_PERCENT
    if isinstance(percent, bool) or not isinstance(percent, int) or not min_percent <= percent <= MAX_PERCENT:
        raise ValueError(f"fan speed must be {min_percent}–{MAX_PERCENT}%")
    channel = 1 if fan == "cpu" else 2
    if int((hwmon / f"pwm{channel}_enable").read_text().strip()) != 1:
        raise ValueError("manual control is not enabled")
    if percent < MIN_PERCENT:
        reason = low_speed_unsafe_reason(hwmon)
        if reason:
            raise ValueError(f"SAFETY_BLOCKED: Refused speed below {MIN_PERCENT}%: {reason}")
    write_value(hwmon / f"pwm{channel}", round(percent * 255 / 100))


def check_low_speed_safety(hwmon):
    cpu_mode = int((hwmon / "pwm1_enable").read_text().strip())
    gpu_mode = int((hwmon / "pwm2_enable").read_text().strip())
    if cpu_mode != 1 and gpu_mode != 1:
        return False, ""
    cpu_pct = round(int((hwmon / "pwm1").read_text().strip()) * 100 / 255)
    gpu_pct = round(int((hwmon / "pwm2").read_text().strip()) * 100 / 255)
    low_active = (cpu_mode == 1 and cpu_pct < MIN_PERCENT) or (gpu_mode == 1 and gpu_pct < MIN_PERCENT)
    if not low_active:
        return False, ""
    reason = low_speed_unsafe_reason(hwmon)
    if reason:
        set_mode(hwmon, "factory")
        return True, f"Thermal safety reverted fans to Factory mode ({reason})"
    return False, ""


def read_status(hwmon, smart_active, safety_notice=""):
    cpu_mode = int((hwmon / "pwm1_enable").read_text().strip())
    gpu_mode = int((hwmon / "pwm2_enable").read_text().strip())
    mode_map = {2: "factory", 1: "manual", 0: "turbo"}
    mode = "smart" if smart_active else mode_map.get(cpu_mode, "unknown")
    if not smart_active and gpu_mode != cpu_mode:
        mode = "mixed"

    def temperature(channel):
        try:
            value = int((hwmon / f"temp{channel}_input").read_text().strip()) / 1000
            return value if 20 <= value <= 120 else None
        except (OSError, ValueError):
            return None

    def percent(channel):
        try:
            raw = int((hwmon / f"pwm{channel}").read_text().strip())
            return max(0, min(100, round(raw * 100 / 255)))
        except (OSError, ValueError):
            return None

    status = {"ok": True, "mode": mode, "cpu_mode": cpu_mode, "gpu_mode": gpu_mode,
              "cpu_speed": percent(1), "gpu_speed": percent(2),
              "cpu_temperature": temperature(1), "gpu_temperature": temperature(2),
              "motherboard_temperature": temperature(3)}
    if safety_notice:
        status["safety_notice"] = safety_notice
    return status


def apply_smart(hwmon):
    temperatures = []
    for channel in (1, 2):
        try:
            temperature = int((hwmon / f"temp{channel}_input").read_text().strip()) / 1000
        except (OSError, ValueError):
            temperature = None
        if temperature is not None and not 20 <= temperature <= 120:
            temperature = None
        temperatures.append(temperature)

    for fan, temperature in zip(("cpu", "gpu"), temperatures):
        if temperature is None or temperature < SMART_WARNING_C:
            write_value(hwmon / ("pwm1_enable" if fan == "cpu" else "pwm2_enable"), 2)
        elif temperature >= SMART_TURBO_C:
            write_value(hwmon / ("pwm1_enable" if fan == "cpu" else "pwm2_enable"), 0)
        else:
            channel = 1 if fan == "cpu" else 2
            write_value(hwmon / f"pwm{channel}_enable", 1)
            percent = round(MIN_PERCENT + (temperature - SMART_WARNING_C) *
                            (MAX_PERCENT - MIN_PERCENT) / (SMART_TURBO_C - SMART_WARNING_C))
            write_value(hwmon / f"pwm{channel}", round(percent * 255 / 100))


def dispatch(request, smart_state, safety_state=None):
    hwmon = find_hwmon()
    action = request.get("action")
    notice = safety_state[0] if safety_state else ""
    if action == "status":
        tripped, trip_msg = check_low_speed_safety(hwmon)
        if tripped and safety_state is not None:
            safety_state[0] = trip_msg
            notice = trip_msg
        return read_status(hwmon, smart_state[0], notice)
    if action == "mode":
        mode = request.get("mode")
        if safety_state is not None:
            safety_state[0] = ""
            notice = ""
        if mode == "smart":
            smart_state[0] = True
            try:
                apply_smart(hwmon)
            except (OSError, ValueError):
                smart_state[0] = False
                set_mode(hwmon, "factory")
                raise
        else:
            set_mode(hwmon, mode)
            smart_state[0] = False
        return read_status(hwmon, smart_state[0], notice)
    if action == "speed":
        allow_low_speed = request.get("allow_low_speed") is True
        if safety_state is not None:
            safety_state[0] = ""
            notice = ""
        set_speed(hwmon, request.get("fan"), request.get("percent"), allow_low_speed=allow_low_speed)
        return read_status(hwmon, smart_state[0], notice)
    raise ValueError("unsupported action")


def _apply_control_permissions(path, mode):
    os.chmod(path, mode)
    if os.geteuid() != 0:
        return
    try:
        gid = grp.getgrnam("acer-nitro-control").gr_gid
    except KeyError:
        return
    os.chown(path, 0, gid)


def serve():
    global stop_requested
    socket_dir = Path(SOCKET_PATH).parent
    socket_dir.mkdir(mode=0o750, parents=True, exist_ok=True)
    _apply_control_permissions(str(socket_dir), 0o750)
    try:
        os.unlink(SOCKET_PATH)
    except FileNotFoundError:
        pass
    smart_state = [False]
    safety_state = [""]
    last_smart = 0.0
    last_safety = 0.0
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(SOCKET_PATH)
    _apply_control_permissions(SOCKET_PATH, 0o660)
    server.listen(8)
    server.settimeout(1.0)
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    try:
        while not stop_requested:
            now = time.monotonic()
            if not smart_state[0] and now - last_safety >= 2:
                try:
                    tripped, trip_msg = check_low_speed_safety(find_hwmon())
                    if tripped:
                        safety_state[0] = trip_msg
                        print(trip_msg, flush=True)
                except (OSError, ValueError, RuntimeError):
                    pass
                last_safety = now
            if smart_state[0] and now - last_smart >= 5:
                try:
                    apply_smart(find_hwmon())
                except (OSError, ValueError, RuntimeError) as exc:
                    print(f"Smart Autofan update failed; reverting to factory mode: {exc}", flush=True)
                    smart_state[0] = False
                    try:
                        set_mode(find_hwmon(), "factory")
                    except (OSError, ValueError, RuntimeError):
                        pass
                last_smart = now
            try:
                client, _ = server.accept()
            except (TimeoutError, InterruptedError):
                continue
            except OSError:
                if stop_requested:
                    break
                raise
            with client:
                try:
                    client.settimeout(2.0)
                    chunks = []
                    received = 0
                    while received < 4096:
                        chunk = client.recv(min(1024, 4096 - received))
                        if not chunk:
                            break
                        chunks.append(chunk)
                        received += len(chunk)
                    raw = b"".join(chunks)
                    if len(raw) >= 4096:
                        raise ValueError("request too large")
                    request = json.loads(raw.decode("utf-8"))
                    response = dispatch(request, smart_state, safety_state)
                except (OSError, ValueError, RuntimeError, json.JSONDecodeError) as exc:
                    msg = str(exc)
                    if msg.startswith("SAFETY_BLOCKED: "):
                        notice_text = msg[len("SAFETY_BLOCKED: "):]
                        safety_state[0] = notice_text
                        response = {"ok": False, "safety_blocked": True, "error": notice_text}
                    else:
                        response = {"ok": False, "error": msg}
                try:
                    client.sendall((json.dumps(response, separators=(",", ":")) + "\n").encode("utf-8"))
                except OSError:
                    pass
    finally:
        try:
            set_mode(find_hwmon(), "factory")
        except (OSError, ValueError, RuntimeError):
            pass
        server.close()
        try:
            os.unlink(SOCKET_PATH)
        except FileNotFoundError:
            pass


if __name__ == "__main__":
    serve()
