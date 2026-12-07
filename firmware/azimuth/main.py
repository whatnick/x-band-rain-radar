"""MicroPython entry point for the Pico azimuth bench controller."""

from controller import Azimuth, Commands, MIN_STEP_HZ


# Example: 200 full steps, 1/16 microstep and 4:1 reduction.
# Verify all four values on the bench before enabling motion.
STEPS_PER_OUTPUT_TURN = 12800
ENCODER_ZERO_COUNT = 0
ENCODER_SIGN = 1
DIR_LEVEL = 1
MOTION_COMMISSIONED = False
SAMPLE_MS = 20


def read_encoder(i2c):
    status = i2c.readfrom_mem(0x36, 0x0B, 1)[0]
    if (status & 0x38) != 0x20:  # Magnet detected, neither too weak nor too strong.
        raise ValueError("encoder_magnet")
    high, low = i2c.readfrom_mem(0x36, 0x0C, 2)
    return ((high & 0x0F) << 8) | low


class StepDir:
    def __init__(self, enable_pin, pwm):
        self.enable_pin = enable_pin
        self.pwm = pwm
        self.hz = 0

    def off(self):
        self.enable_pin.value(1)
        self.pwm.duty_u16(0)
        self.hz = 0

    def apply(self, hz):
        if not hz:
            self.off()
        elif self.hz != hz:
            self.pwm.freq(hz)
            if not self.hz:
                self.enable_pin.value(0)
                self.pwm.duty_u16(32768)
            self.hz = hz


def main():
    from machine import I2C, PWM, UART, WDT, Pin
    from time import sleep_ms, ticks_diff, ticks_ms

    wake = Pin(17, Pin.OUT, value=0)  # External pull-down on nSLEEP/nRESET.
    enable = Pin(16, Pin.OUT, value=1)
    Pin(15, Pin.OUT, value=DIR_LEVEL)
    driver = StepDir(enable, PWM(Pin(14), freq=MIN_STEP_HZ, duty_u16=0))
    controller = Azimuth(STEPS_PER_OUTPUT_TURN, ENCODER_ZERO_COUNT, ENCODER_SIGN,
                         MOTION_COMMISSIONED)
    commands = Commands(controller)
    bus = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000, timeout=5000)
    uart = UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1), timeout=0)
    sleep_ms(100)  # Keep the drive disabled during sensor power-up.
    watchdog = WDT(timeout=500)

    try:
        wake.value(1)
        sleep_ms(2)
        previous = ticks_ms()
        sample_ticks = "-"
        while True:
            now = ticks_ms()
            elapsed = ticks_diff(now, previous)
            if elapsed >= SAMPLE_MS:
                previous = now
                try:
                    raw = read_encoder(bus)
                except OSError:
                    controller.trip("encoder_io")
                except ValueError as exc:
                    controller.trip(str(exc))
                else:
                    controller.update(raw, elapsed)
                    if not controller.fault:
                        sample_ticks = now
                driver.apply(controller.step_hz)
                watchdog.feed()
            # Bound work per iteration; replies are short and the UART is polled.
            waiting = uart.any()
            if waiting:
                for byte in uart.read(min(waiting, 32)) or b"":
                    reply = commands.receive(byte, sample_ticks)
                    if reply is not None:
                        driver.apply(controller.step_hz)  # STOP acts before replying.
                        uart.write((reply + "\n").encode())
            sleep_ms(1)
    finally:
        driver.off()
        wake.value(0)


if __name__ == "__main__":
    main()
