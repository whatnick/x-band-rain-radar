import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "firmware" / "azimuth"))
sys.path.insert(0, str(ROOT / "software"))

from azimuth_bench import stream
from controller import Azimuth, Commands, COUNTS
from main import StepDir, read_encoder


class AzimuthTests(unittest.TestCase):
    def test_wrap_both_directions_and_calibrated_zero(self):
        axis = Azimuth(12800, zero_count=4095, encoder_sign=1)
        for raw, expected in ((4094, 4095), (4095, 4096), (0, 4097), (4095, 4096)):
            axis.update(raw, 20)
            self.assertEqual(axis.position_counts, expected)
        self.assertEqual(axis.status(80), "STATE DISARMED 80 4096 0.000 -0.732 0")

    def test_inverted_encoder_reports_positive_rotation(self):
        axis = Azimuth(12800, zero_count=0, encoder_sign=-1)
        axis.update(0, 20)
        axis.update(4093, 20)
        self.assertEqual(axis.position_counts, 3)
        self.assertGreater(axis.measured_rpm, 0)

    def test_continuous_rotation_ramps_and_tracks_multiple_turns(self):
        axis = Azimuth(12800, zero_count=0, encoder_sign=1, commissioned=True)
        raw_count = 4000.0
        axis.update(round(raw_count), 20)
        axis.arm()
        axis.run(12)
        for tick in range(750):
            if tick % 10 == 0:
                axis.heartbeat()
            raw_count += axis.step_hz * (20 * COUNTS / (1000 * 12800))
            axis.update(round(raw_count) % COUNTS, 20)
            if tick == 10:
                self.assertLess(axis.step_hz, 2560)  # Still ramping.
        self.assertIsNone(axis.fault)
        self.assertEqual(axis.step_hz, 2560)
        self.assertEqual(axis.position_counts, round(raw_count))
        self.assertGreater(axis.position_counts, COUNTS * 3)
        axis.stop()
        self.assertEqual(axis.step_hz, 0)
        with self.assertRaisesRegex(ValueError, "Not armed"):
            axis.run(1)

    def start_axis(self):
        axis = Azimuth(12800, 0, 1, commissioned=True)
        axis.update(100, 20)
        axis.arm()
        axis.run(2)
        return axis

    def test_stalled_or_reversing_encoder_latches_fault(self):
        for delta in (0, -2):
            with self.subTest(delta=delta):
                axis = self.start_axis()
                for tick in range(1, 35):
                    axis.heartbeat()
                    axis.update(100 + delta * tick, 20)
                self.assertEqual(axis.fault, "following_error")
                self.assertEqual(axis.step_hz, 0)
                axis.stop()
                with self.assertRaisesRegex(ValueError, "Reset controller"):
                    axis.arm()

    def test_invalid_sample_stops_without_inventing_position(self):
        for raw, elapsed, fault in (
            (2148, 20, "encoder_jump"), (101, 101, "sample_gap"),
            (COUNTS, 20, "encoder_range"),
        ):
            with self.subTest(fault=fault):
                axis = self.start_axis()
                axis.update(raw, elapsed)
                self.assertEqual(axis.position_counts, 100)
                self.assertEqual((axis.step_hz, axis.fault), (0, fault))

    def test_heartbeat_timeout_stops_a_running_motor(self):
        axis = self.start_axis()
        for _ in range(38):
            # Keep the samples plausible so loss of command is the fault.
            raw = axis.last_raw + round(axis.step_hz * 20 * COUNTS / (1000 * 12800))
            axis.update(raw % COUNTS, 20)
        self.assertEqual((axis.step_hz, axis.fault), (0, "heartbeat_timeout"))

    def test_encoder_fault_disables_active_drive(self):
        axis = self.start_axis()
        for _ in range(3):
            axis.update(100, 20)
        self.assertGreater(axis.step_hz, 0)
        axis.trip("encoder_io")
        axis.heartbeat()
        self.assertEqual((axis.step_hz, axis.fault), (0, "encoder_io"))

    def test_serial_commands_are_bounded_and_do_not_arm_implicitly(self):
        axis = Azimuth(12800, 0, 1)
        commands = Commands(axis)

        def send(command):
            for byte in command + b"\n":
                reply = commands.receive(byte, 20)
            return reply

        axis.update(100, 20)
        self.assertEqual(send(b"PING"), "OK")
        self.assertEqual(send(b"ARM"), "ERR Motion not commissioned")
        self.assertEqual(send(b"RUN 2"), "ERR Not armed")
        self.assertEqual(send(b"Z" * 60), "ERR command too long")
        self.assertTrue(send(b"STATUS\r").startswith("STATE DISARMED 20 "))

    def test_magnet_status_and_enable_sequence(self):
        bus, pin, pwm = Mock(), Mock(), Mock()
        driver = StepDir(pin, pwm)
        call_order = Mock()
        call_order.attach_mock(pin, "pin")
        call_order.attach_mock(pwm, "pwm")
        bus.readfrom_mem.side_effect = [b"\x20", b"\x0a\xbc", b"\x18"]
        self.assertEqual(read_encoder(bus), 0xABC)
        with self.assertRaisesRegex(ValueError, "encoder_magnet"):
            read_encoder(bus)
        driver.apply(200)
        driver.apply(0)
        self.assertEqual(
            [str(call) for call in call_order.mock_calls],
            ["call.pwm.freq(200)", "call.pin.value(0)", "call.pwm.duty_u16(32768)",
             "call.pin.value(1)", "call.pwm.duty_u16(0)"],
        )

    def test_host_attempts_stop_when_feedback_faults(self):
        port = Mock()
        port.readline.side_effect = [b"OK\n", b"OK\n", b"OK\n",
                                     b"STATE FAULT:encoder_io - - - 0.0 0\n", b"OK\n"]
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, "FAULT:encoder_io"):
                stream(port, 2, 1)
        port.write.assert_called_with(b"STOP\n")

    def test_host_does_not_report_success_without_stop_ack(self):
        port = Mock()
        port.readline.side_effect = [b"OK\n", b"OK\n", b""]
        with patch("azimuth_bench.time.monotonic", side_effect=[0, 2]):
            with self.assertRaisesRegex(RuntimeError, "STOP not confirmed"):
                stream(port, 2, 1)


if __name__ == "__main__":
    unittest.main()
