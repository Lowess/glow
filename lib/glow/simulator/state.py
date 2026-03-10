#!/usr/bin/env python
# -*- coding: utf-8 -*-

import threading
import time
from copy import deepcopy

VALID_EDGES = {"top", "right", "bottom", "left"}
VALID_PATHS = {"edge", "perimeter", "u"}


def color_to_rgb(color):
    return [(color >> 16) & 0xFF, (color >> 8) & 0xFF, color & 0xFF]


class FrameStore:
    def __init__(self):
        self._frame = None
        self._frame_id = 0
        self._lock = threading.Lock()

    def publish(self, pixels, brightness):
        with self._lock:
            self._frame_id += 1
            self._frame = {
                "frame_id": self._frame_id,
                "timestamp": time.time(),
                "brightness": int(brightness),
                "pixels": [color_to_rgb(pixel) for pixel in pixels],
            }
            return deepcopy(self._frame)

    def get(self):
        with self._lock:
            return deepcopy(self._frame)

    def reset(self):
        with self._lock:
            self._frame = None
            self._frame_id = 0


frame_store = FrameStore()


def _box_payload(box):
    return {
        "id": str(box.get("id", "")),
        "label": box.get("label") or box.get("id") or "Box",
        "x": float(box.get("x", 0)),
        "y": float(box.get("y", 0)),
        "width": float(box.get("width", 25)),
        "height": float(box.get("height", 40)),
    }


def _boxes_from_settings(settings):
    glow_settings = settings.as_dict().get("GLOW") or settings.as_dict().get("glow", {})
    simulator_settings = glow_settings.get("SIMULATOR") or glow_settings.get(
        "simulator", {}
    )
    boxes = simulator_settings.get("BOXES") or simulator_settings.get("boxes", [])
    return [_box_payload(box) for box in boxes]


def _normalize_edge(edge):
    if edge is None:
        return None

    edge = str(edge).lower()
    if edge not in VALID_EDGES:
        return None
    return edge


def _normalize_path(path):
    if path is None:
        return None

    path = str(path).lower()
    if path not in VALID_PATHS:
        return None
    return path


def _frame_from_strip(strips):
    if not strips:
        return {"frame_id": 0, "timestamp": None, "brightness": 255, "pixels": []}

    pixel_strip = strips[0].strip
    return {
        "frame_id": 0,
        "timestamp": None,
        "brightness": int(pixel_strip.getBrightness()),
        "pixels": [color_to_rgb(pixel) for pixel in pixel_strip.getPixels()],
    }


def build_simulator_state(strips, settings):
    frame = frame_store.get() or _frame_from_strip(strips)
    payload = dict(frame)
    payload["pixel_count"] = len(payload["pixels"])
    payload["boxes"] = _boxes_from_settings(settings)
    payload["strips"] = []

    for strip in strips:
        strip_payload = strip.to_simulator_json()
        strip_payload["edge"] = _normalize_edge(strip_payload["edge"])
        strip_payload["path"] = _normalize_path(strip_payload["path"]) or (
            "edge" if strip_payload["edge"] else "perimeter"
        )
        payload["strips"].append(strip_payload)

    return payload
