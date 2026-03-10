#!/usr/bin/env python
# -*- coding: utf-8 -*-

import pytest
from glow.colors import palette
from glow.strips import GlowStrip, StripFactory


@pytest.fixture(scope="session")
def gstrip():
    neopixel = StripFactory.create(size=20)
    gs = GlowStrip(
        name="unit-glow",
        strip=neopixel,
        start=0,
        stop=19,
        effects=[],
        delay=0,
    )
    gs.paint(pixels=[palette["red"]] * 10)
    return gs
