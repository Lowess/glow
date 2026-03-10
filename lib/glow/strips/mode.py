#!/usr/bin/env python
# -*- coding: utf-8 -*-
import os

SIMULATOR_ALIASES = {"1", "true", "yes", "simulator"}
WEB_ALIASES = {"web"}
TERMINAL_ALIASES = {"terminal"}
HARDWARE_ALIASES = {"0", "false", "no", "off", "rpi", "hardware"}


def requested_simulator_mode(has_hardware: bool) -> str:
    mode = os.environ.get("GLOW_SIMULATOR_MODE", "").strip().lower()

    if mode in TERMINAL_ALIASES:
        return "terminal"

    if mode in WEB_ALIASES or mode in SIMULATOR_ALIASES:
        return "web"

    if mode in HARDWARE_ALIASES:
        return "hardware" if has_hardware else "web"

    return "hardware" if has_hardware else "web"
