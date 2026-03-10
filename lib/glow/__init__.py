#!/usr/bin/env python
# -*- coding: utf-8 -*-
import atexit
import logging
import math
import os
from logging.config import dictConfig

from apscheduler.schedulers import SchedulerAlreadyRunningError
from flask import Flask, redirect, render_template, send_from_directory, url_for
from flask_apscheduler import APScheduler
from flask_cors import CORS

from glow.colors import palette
from glow.conf import settings
from glow.effects import EffectFactory
from glow.light import Light, LightManager
from glow.simulator.state import frame_store
from glow.simulator.terminal import terminal_renderer
from glow.strips import GlowStrip, StripFactory, StripManager
from glow.strips.factory import should_use_simulator
from glow.strips.mode import requested_simulator_mode

# from glow.scheduler import init_scheduler
light_manager = LightManager()
strip_manager = StripManager()
scheduler = APScheduler()
# init_scheduler(scheduler)

# Initialize logging
dictConfig(settings.LOGGING)
logger = logging.getLogger(__name__)
SIMULATOR_RENDER_INTERVAL = 0.05


def configure_terminal_logging() -> None:
    if requested_simulator_mode(has_hardware=False) != "terminal":
        return

    logging.getLogger().setLevel(logging.WARNING)
    logging.getLogger("glow").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.ERROR)
    logging.getLogger("flask_apscheduler").setLevel(logging.ERROR)
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    logging.getLogger("werkzeug.serving").setLevel(logging.ERROR)


def init_glow_strips():
    strip_manager.clear()
    frame_store.reset()
    simulator_mode = should_use_simulator()
    neopixel = StripFactory.create(size=settings.GLOW.NEOPIXEL.SIZE)

    # Strip setup
    for strip_settings in settings.GLOW.STRIPS:
        logger.debug("Initializig Glow strip with: {}".format(strip_settings))

        # Build the list of effects based on provided settings
        effects = []
        for effect_settings in strip_settings.get("effects", []):
            effect = EffectFactory.create(**effect_settings)
            effects.append(effect)

        # Create the Glow strip
        gstrip = GlowStrip(
            name=strip_settings.get("name", "unknown"),
            strip=neopixel,
            start=strip_settings["start"],
            stop=strip_settings["stop"],
            effects=effects,
            delay=0 if simulator_mode else strip_settings.get("delay", 0),
            box_id=strip_settings.get("box_id"),
            edge=strip_settings.get("edge"),
            path=strip_settings.get("path"),
            reverse=strip_settings.get("reverse", False),
        )

        # Define Glow strip default colors and define first paint rendering
        colors = []
        logger.info("Fill is {}".format(strip_settings.get("fill", False)))
        if strip_settings.get("fill", False):
            if len(strip_settings["colors"]) > 0:
                fill = math.ceil(len(gstrip) / len(strip_settings["colors"]))
                pattern = [palette[color] for color in strip_settings["colors"] * fill]
                logger.info("Pattern is {0}".format(pattern))
                colors = pattern[: len(gstrip)]
        else:
            colors = [palette[color] for color in strip_settings["colors"]]

        # Fill strip with pixels
        gstrip.paint(pixels=colors)

        # Add the strip to the manager
        strip_manager.add(gstrip)

    if simulator_mode and requested_simulator_mode(has_hardware=False) == "terminal":
        terminal_renderer.configure(strip_manager.strips)

    if neopixel is not None:
        neopixel.show()


def schedule_strip(strip, active=True):
    if active:
        scheduler.add_job(
            id=strip.name,
            func=strip.render,
            trigger="interval",
            seconds=SIMULATOR_RENDER_INTERVAL,
            replace_existing=True,
            coalesce=True,
            max_instances=1,
        )
        return

    if scheduler.get_job(strip.name) is not None:
        scheduler.remove_job(strip.name)


def init_simulator_jobs():
    if not should_use_simulator():
        return

    for gstrip in strip_manager.strips:
        if gstrip.effects:
            schedule_strip(gstrip, active=True)


def init_glow_lights():
    light_manager.clear()
    for light in settings["glow"]["lights"]:
        light_obj = Light(**light)
        light_manager.add(light_obj)


def create_app(enable_scheduler: bool = True):
    app = Flask(__name__)
    app.config["SCHEDULER_TIMEZONE"] = "UTC"
    CORS(app)
    configure_terminal_logging()
    logger.info("Glow initialized with: {}".format(settings.to_dict()))

    # ApsScheduler
    if enable_scheduler:
        try:
            scheduler.init_app(app)
            scheduler.start()
        except SchedulerAlreadyRunningError:
            pass

    # Glow setup
    init_glow_strips()
    if enable_scheduler:
        init_simulator_jobs()

    # Light setup
    init_glow_lights()

    ################################################################################
    # Blueprints registration
    ################################################################################

    from glow.config import config
    from glow.glow import glow
    from glow.light.controllers import light
    from glow.simulator.controllers import simulator
    from glow.ui import ui

    app.register_blueprint(glow)
    app.register_blueprint(light)
    app.register_blueprint(simulator)
    app.register_blueprint(ui)
    app.register_blueprint(config)

    @app.template_filter()
    def to_hex(decimal):
        return hex(decimal).split("x")[-1].zfill(6)

    @app.route("/", methods=["GET"])
    def index(error=None):
        return redirect(url_for("ui.display"))

    @app.route("/favicon.ico")
    def favicon():
        return send_from_directory(
            os.path.join(app.root_path, "static"),
            "img/favicon.ico",
            mimetype="image/vnd.microsoft.icon",
        )

    def cleanup():
        for gstrip in strip_manager.strips:
            gstrip.off()

    atexit.register(cleanup)

    ################################################################################
    # Global errors handling
    ################################################################################

    if not app.config["DEBUG"]:

        @app.errorhandler(500)
        def internal_server_error(error):
            return render_template("error.html", error=str(error), code=500), 500

        @app.errorhandler(404)
        def page_not_found(error):
            return render_template("error.html", error=str(error), code=404), 404

        @app.errorhandler(Exception)
        def exception_handler(error):
            return render_template("error.html", error=error)

    return app
