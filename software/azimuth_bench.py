"""Keep a bench controller's motion lease alive and log timestamped encoder replies."""

import argparse
import math
import sys
import time


def exchange(port, command):
    port.write((command + "\n").encode("ascii"))
    reply = port.readline().decode("ascii").strip()
    if not reply:
        raise RuntimeError(f"No controller reply to {command}")
    expected = "STATE " if command == "STATUS" else "OK"
    if (expected == "OK" and reply != expected) or (
            expected != "OK" and not reply.startswith(expected)):
        raise RuntimeError(f"{command}: {reply}")
    return reply


def stream(port, rpm, seconds):
    exchange(port, "ARM")
    try:
        exchange(port, f"RUN {rpm}")
        start = time.monotonic()
        while not seconds or time.monotonic() - start < seconds:
            exchange(port, "PING")
            report = exchange(port, "STATUS")
            print(report, flush=True)
            if report.startswith("STATE FAULT:"):
                raise RuntimeError(report)
            if report.startswith("STATE DISARMED"):
                raise RuntimeError("Controller disarmed or reset during run")
            time.sleep(0.20)
    finally:
        failed = sys.exc_info()[0] is not None
        try:
            exchange(port, "STOP")
        except (RuntimeError, OSError, UnicodeError) as exc:
            message = f"STOP not confirmed; relying on the controller lease: {exc}"
            if not failed:
                raise RuntimeError(message) from exc
            print(message, file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="USB-to-UART adapter (e.g. /dev/ttyUSB0 or COM5)")
    parser.add_argument("rpm", type=float, nargs="?",
                        help="Positive output RPM (0.5 to 12); omit for read-only status")
    parser.add_argument("--seconds", type=float, default=5, help="Run time; 0 = until Ctrl-C")
    args = parser.parse_args()
    if args.rpm is not None and not 0.5 <= args.rpm <= 12:
        parser.error("Use 0.5 to 12 RPM")
    if not math.isfinite(args.seconds) or args.seconds < 0:
        parser.error("Use a finite nonnegative run time")
    try:
        import serial
    except ModuleNotFoundError:
        parser.error("Install pyserial in the host Python environment")
    try:
        with serial.Serial(args.port, 115200, timeout=0.15, write_timeout=0.15) as port:
            port.reset_input_buffer()
            if args.rpm is None:
                print(exchange(port, "STATUS"))
            else:
                stream(port, args.rpm, args.seconds)
    except KeyboardInterrupt:
        return 130
    except (RuntimeError, OSError, UnicodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
