#!/usr/bin/env python
# -*- coding: utf-8 -*-

import time

from glow.colors import palette
from glow.effects.effect import Effect


class ChaseEffect(Effect):
    def __init__(
        self,
        name: str,
        colors: list,
        width: int = 8,
        speed: float = 12.0,
        clockwise: bool = True,
    ):
        super().__init__(name)
        self._colors = colors or [palette["white"]]
        self._width = max(1, int(width))
        self._speed = float(speed)
        self._clockwise = clockwise

    def __str__(self):
        return "{} (width={}, speed={}, clockwise={}, colors={})".format(
            super().__str__(), self._width, self._speed, self._clockwise, self._colors
        )

    def colorize(self) -> None:
        total_pixels = int(self._context.get("total_pixels", len(self._pixels) or 1))
        strip_start = int(self._context.get("strip_start", 0))

        if total_pixels <= 0:
            return

        phase = int(time.monotonic() * self._speed) % total_pixels
        if not self._clockwise:
            phase = (total_pixels - phase) % total_pixels

        for index in range(len(self._pixels)):
            self._pixels[index] = palette["none"]

            global_index = strip_start + index
            distance = (global_index - phase) % total_pixels
            if distance < self._width:
                self._pixels[index] = self._colors[distance % len(self._colors)]
