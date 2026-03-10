#!/usr/bin/env python
# -*- coding: utf-8 -*-

import logging
from enum import Enum
from time import sleep

from glow.colors import palette

logger = logging.getLogger(__name__)


class GlowMode(Enum):
    ON = "ON"
    OFF = "OFF"
    SLEEP = "SLEEP"


class GlowStrip:
    def __init__(
        self,
        name,
        strip,
        start,
        stop,
        effects: list = None,
        delay: float = 0.0,
        box_id: str = None,
        edge: str = None,
        path: str = None,
        reverse: bool = False,
    ):
        # Create NeoPixel object with appropriate configuration.
        # Intialize the library (must be called once before other functions).
        self._name = name
        self._strip = strip
        self._slice = slice(start, stop)
        self._effects = effects
        self._delay = delay
        self._box_id = box_id
        self._edge = edge
        self._path = path
        self._reverse = reverse

    def __repr__(self):
        return "<{}>(slice=[{}:{}], effect={})".format(
            self._strip, self._slice.start, self._slice.stop, self._effects
        )

    def __str__(self):
        return "%s" % self._strip

    def __len__(self):
        return self._slice.stop - self._slice.start

    def to_json(self):
        return {
            "name": self.name,
            # "strip": str(self.strip),
            "start": self.start,
            "stop": self.stop,
            "effects": [e.to_json() for e in self.effects],
        }

    def to_simulator_json(self):
        return {
            "name": self.name,
            "start": self.start,
            "stop": self.stop,
            "box_id": self.box_id,
            "edge": self.edge,
            "path": self.path,
            "reverse": self.reverse,
            "size": len(self),
        }

    @property
    def name(self):
        return self._name

    @property
    def strip(self):
        return self._strip

    @property
    def start(self):
        return self._slice.start

    @property
    def stop(self):
        return self._slice.stop

    @property
    def effects(self):
        return self._effects

    @property
    def box_id(self):
        return self._box_id

    @property
    def edge(self):
        return self._edge

    @property
    def reverse(self):
        return self._reverse

    @property
    def path(self):
        return self._path

    def off(self):
        """Switch off the strip."""
        for i in range(int(self.start), int(self.stop)):
            self._strip.setPixelColor(i, palette["none"])
        self.show()

    def show(self) -> None:
        self._strip.show()

    def colorize(self, color, start=None, stop=None):
        """
        Colorize strip leds with `color` from `start` to `stop`.
        By default the whole strip will be colorized if `start and `stop`
        remain `None`.
        """

        if start is None:
            start = self.start
        if stop is None:
            stop = self.stop

        logger.info(f"Colorize from {start} -> {stop} with [{color}]")
        for i in range(int(start), int(stop)):
            self.strip.setPixelColor(i, color)

    def paint(self, pixels) -> None:
        for i, pixel in enumerate(pixels):
            # logger.info("Painting [{}] in {}".format(self.start + i, pixel))
            self._strip.setPixelColor(self.start + i, pixel)

    def dim(self, brightness: int) -> None:
        self._strip.setBrightness(brightness)

    def render(self):
        if not self._effects:
            self.show()
            if self._delay:
                sleep(self._delay)
            return

        new_pixels = []
        new_brightness = None

        for effect in self._effects:
            pixels = self._strip.getPixels()
            sub_pixels = list(pixels[self._slice])

            logger.debug(
                "Pixels before {} effect (on {}:{}) -> {}".format(
                    effect, self._slice.start, self._slice.stop, sub_pixels
                )
            )

            effect.set_context(
                strip_start=self.start,
                strip_stop=self.stop,
                total_pixels=self._strip.numPixels(),
            )
            new_sub_pixels, new_brightness = effect.apply(sub_pixels)

            logger.debug(
                "Pixels after {} effect (on {}:{}) -> {}".format(
                    effect, self._slice.start, self._slice.stop, new_pixels
                )
            )

            new_pixels += new_sub_pixels

            self.paint(new_sub_pixels)

            if new_brightness is not None:
                logger.debug(
                    "Brightness was changed to {} by {} effect".format(
                        new_brightness, effect
                    )
                )
                self.dim(brightness=new_brightness)

            self.show()
            sleep(self._delay)
