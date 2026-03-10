#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Import flask dependencies
from flask import Blueprint, render_template

from glow import strip_manager
from glow.conf import settings
from glow.simulator.state import build_simulator_state

# Define a blueprint
ui = Blueprint("ui", __name__, url_prefix="/ui")


@ui.route("", methods=["GET"])
def display():
    simulator_state = build_simulator_state(strip_manager.strips, settings)
    return render_template(
        "simulator/dashboard.html",
        strips=strip_manager.strips,
        simulator_state=simulator_state,
    )
