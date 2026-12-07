"""Hardware-independent control and encoder tracking for the azimuth bench rig."""

COUNTS = 4096
MIN_RPM = 0.5
MAX_RPM = 12
ACCEL_RPM_PER_SECOND = 2
MIN_STEP_HZ = 20
MAX_STEP_HZ = 20000
MAX_SAMPLE_GAP_MS = 100
HEARTBEAT_MS = 750
FOLLOWING_WINDOW_MS = 500


class Azimuth:
    def __init__(self, steps_per_turn, zero_count, encoder_sign, commissioned=False):
        if (not 0 <= zero_count < COUNTS or encoder_sign not in (-1, 1)
                or steps_per_turn * MIN_RPM / 60 < MIN_STEP_HZ
                or steps_per_turn * MAX_RPM / 60 > MAX_STEP_HZ):
            raise ValueError("Invalid bench calibration")
        self.steps_per_turn = steps_per_turn
        self.zero_count = zero_count
        self.encoder_sign = encoder_sign
        self.commissioned = commissioned
        self.last_raw = None
        self.position_counts = None
        self.measured_rpm = 0.0
        self.armed = False
        self.fault = None
        self.stop()

    def stop(self):
        self.armed = False
        self.target_rpm = self.drive_rpm = 0.0
        self.step_hz = self.lease_ms = 0
        self._reset_window()

    def trip(self, reason):
        if self.fault is None:
            self.fault = reason
        self.stop()

    def arm(self):
        if self.fault:
            raise ValueError("Reset controller after clearing " + self.fault)
        if not self.commissioned:
            raise ValueError("Motion not commissioned")
        if self.last_raw is None:
            raise ValueError("No valid encoder sample")
        if self.armed:
            raise ValueError("Already armed")
        self.armed = True
        self.heartbeat()

    def heartbeat(self):
        if self.armed:
            self.lease_ms = HEARTBEAT_MS

    def run(self, rpm):
        if not self.armed:
            raise ValueError("Not armed")
        if not MIN_RPM <= rpm <= MAX_RPM:
            raise ValueError("RPM out of range")
        self.target_rpm = rpm

    def _reset_window(self):
        self.window_ms = self.window_counts = 0
        self.expected_counts = 0.0

    def update(self, raw, elapsed_ms):
        if self.fault:
            return
        if not 0 < elapsed_ms <= MAX_SAMPLE_GAP_MS:
            self.trip("sample_gap")
            return
        if not 0 <= raw < COUNTS:
            self.trip("encoder_range")
            return
        delta = 0
        if self.last_raw is None:
            self.position_counts = (self.encoder_sign * (raw - self.zero_count)) % COUNTS
        else:
            delta = ((raw - self.last_raw + COUNTS // 2) % COUNTS - COUNTS // 2)
            delta *= self.encoder_sign
            # A 2x overspeed limit plus four counts of sample/position tolerance
            # is well below the half-turn ambiguity at the maximum sample gap.
            if abs(delta) > 4 + 2 * MAX_RPM * COUNTS * elapsed_ms / 60000:
                self.trip("encoder_jump")
                return
            self.position_counts += delta
        self.last_raw = raw
        self.measured_rpm = delta * 60000 / (COUNTS * elapsed_ms)
        if not self.armed:
            return
        self.lease_ms -= elapsed_ms
        if self.lease_ms <= 0:
            self.trip("heartbeat_timeout")
            return
        if self.step_hz:
            # Compare actual motion with the output rate held during this interval.
            self.expected_counts += self.step_hz * elapsed_ms * COUNTS / (
                1000 * self.steps_per_turn)
            self.window_counts += delta
            self.window_ms += elapsed_ms
            if self.window_ms >= FOLLOWING_WINDOW_MS:
                if abs(self.window_counts - self.expected_counts) > (
                        self.expected_counts * 0.5 + 3):
                    self.trip("following_error")
                    return
                self._reset_window()
        limit = ACCEL_RPM_PER_SECOND * elapsed_ms / 1000
        change = self.target_rpm - self.drive_rpm
        self.drive_rpm += max(-limit, min(limit, change))
        hz = round(self.drive_rpm * self.steps_per_turn / 60)
        self.step_hz = hz if hz >= MIN_STEP_HZ else 0

    def status(self, ticks_ms):
        if self.fault:
            state = "FAULT:" + self.fault
        elif self.step_hz:
            state = "RUNNING"
        else:
            state = "ARMED" if self.armed else "DISARMED"
        counts = self.position_counts
        angle = "-" if counts is None else "{:.3f}".format((counts % COUNTS) * 360 / COUNTS)
        return "STATE {} {} {} {} {:.3f} {}".format(
            state, ticks_ms, "-" if counts is None else counts,
            angle, self.measured_rpm, self.step_hz)


class Commands:
    def __init__(self, controller):
        self.controller = controller
        self.buffer = bytearray()
        self.overflow = False

    def receive(self, byte, ticks_ms):
        if byte != 10:  # LF; an optional preceding CR is stripped.
            if not self.overflow:
                if len(self.buffer) >= 32:
                    self.overflow = True
                else:
                    self.buffer.append(byte)
            return None
        try:
            if self.overflow:
                return "ERR command too long"
            words = bytes(self.buffer).decode().strip().split()
            return self._dispatch(words, ticks_ms)
        except ValueError as exc:
            return "ERR " + str(exc)
        finally:
            self.buffer = bytearray()
            self.overflow = False

    def _dispatch(self, words, ticks_ms):
        if words == ["ARM"]:
            self.controller.arm()
        elif words == ["STOP"]:
            self.controller.stop()
        elif words == ["PING"]:
            self.controller.heartbeat()
        elif words == ["STATUS"]:
            return self.controller.status(ticks_ms)
        elif len(words) == 2 and words[0] == "RUN":
            self.controller.run(float(words[1]))
        else:
            raise ValueError("Unknown command")
        return "OK"
