#!/usr/bin/env python
# -*- coding: utf-8 -*-


def Color(red, green, blue):
    """Convert the provided red, green, blue color to a 24-bit color value.
    Each color component should be a value 0-255 where 0 is the lowest intensity
    and 255 is the highest intensity.
    """
    return (red << 16) | (green << 8) | blue


def TrueColor(rgb):
    b = (rgb >> 16) & 0xFF
    g = (rgb >> 8) & 0xFF
    r = rgb & 0xFF
    return (r, g, b)
