#!/usr/bin/env python
# -*- coding: utf-8 -*-

from flask import Blueprint, jsonify, render_template

from glow import strip_manager
from glow.conf import settings
from glow.simulator.state import build_simulator_state

simulator = Blueprint("simulator", __name__, url_prefix="/simulator")


@simulator.route("", methods=["GET"])
@simulator.route("/", methods=["GET"])
def display():
    simulator_state = build_simulator_state(strip_manager.strips, settings)
    return render_template(
        "simulator/dashboard.html",
        strips=strip_manager.strips,
        simulator_state=simulator_state,
    )


@simulator.route("/state", methods=["GET"])
def state():
    return jsonify(build_simulator_state(strip_manager.strips, settings))
