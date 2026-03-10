#!/usr/bin/env python
# -*- coding: utf-8 -*-

import atexit
import shutil
import sys
import threading
import time

from colors import color


class TerminalRenderer:
    def __init__(self, fps: float = 20.0):
        self._fps = fps
        self._strips = []
        self._frame_id = 0
        self._last_render = 0.0
        self._initialized = False
        self._lock = threading.Lock()

    def configure(self, strips) -> None:
        self._strips = [strip.to_simulator_json() for strip in strips]

    def _enter(self) -> None:
        if self._initialized or not sys.stdout.isatty():
            return

        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J\x1b[H")
        sys.stdout.flush()
        atexit.register(self.close)
        self._initialized = True

    def close(self) -> None:
        if not self._initialized or not sys.stdout.isatty():
            return

        try:
            sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
            sys.stdout.flush()
        finally:
            self._initialized = False

    def _pixel_cell(self, pixel: int) -> str:
        red = (pixel >> 16) & 0xFF
        green = (pixel >> 8) & 0xFF
        blue = pixel & 0xFF
        return color("  ", bg=(red, green, blue))

    def _strip_line(self, strip, pixels) -> str:
        header = "{} {:>3}-{:>3} ".format(
            strip["name"][:16].ljust(16), strip["start"], strip["stop"] - 1
        )
        cells = "".join(
            self._pixel_cell(pixel) for pixel in pixels[strip["start"] : strip["stop"]]
        )
        return "{}{}".format(header, cells)

    def render(self, pixels, brightness: int) -> None:
        if not pixels:
            return

        now = time.monotonic()
        if now - self._last_render < (1.0 / self._fps):
            return

        with self._lock:
            now = time.monotonic()
            if now - self._last_render < (1.0 / self._fps):
                return

            self._enter()
            self._frame_id += 1
            self._last_render = now

            lit_pixels = sum(1 for pixel in pixels if pixel != 0)
            size = shutil.get_terminal_size((160, 40))
            divider = "-" * min(size.columns, 120)

            lines = [
                "Glow Terminal Simulator",
                "frame={} brightness={} lit={}/{}".format(
                    self._frame_id, brightness, lit_pixels, len(pixels)
                ),
                divider,
            ]

            if self._strips:
                for strip in self._strips:
                    lines.append(self._strip_line(strip, pixels))
            else:
                lines.append("".join(self._pixel_cell(pixel) for pixel in pixels))

            output = "\x1b[H{}\n\x1b[0J\x1b[0m".format("\n".join(lines))
            sys.stdout.write(output)
            sys.stdout.flush()


terminal_renderer = TerminalRenderer()
