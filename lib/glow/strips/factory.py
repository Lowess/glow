#!/usr/bin/env python
# -*- coding: utf-8 -*-

from glow.conf import settings
from glow.strips.mode import requested_simulator_mode
from glow.strips.stdout_strip import StdoutPixelStrip

try:
    from rpi_ws281x import PixelStrip as Ws281xPixelStrip
except ImportError:
    Ws281xPixelStrip = None


def should_use_simulator():
    return (
        requested_simulator_mode(has_hardware=Ws281xPixelStrip is not None)
        != "hardware"
    )


class StripFactory:
    @staticmethod
    def create(size, name="neopixel"):
        pin = settings.GLOW.NEOPIXEL.PIN
        freq_hz = settings.GLOW.NEOPIXEL.FREQ_HZ
        dma = settings.GLOW.NEOPIXEL.DMA
        invert = settings.GLOW.NEOPIXEL.INVERT
        brightness = settings.GLOW.NEOPIXEL.BRIGHTNESS
        channel = settings.GLOW.NEOPIXEL.CHANNEL

        strip = None
        if name.lower() == "neopixel":
            # Create NeoPixel object with appropriate configuration.
            pixel_strip_cls = (
                StdoutPixelStrip if should_use_simulator() else Ws281xPixelStrip
            )
            strip = pixel_strip_cls(
                size, pin, freq_hz, dma, invert, brightness, channel
            )
            # Intialize the library (must be called once before other functions).
            strip.begin()

        return strip
