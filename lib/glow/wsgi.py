#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""Package entrypoint for the Glow web service."""

import sys

import gunicorn.app.wsgiapp as wsgi


def main() -> None:
    if len(sys.argv) == 1:
        sys.argv.extend(
            [
                "glow.wsgi:create_app()",
                "-c",
                "python:glow.gunicorn",
                "-w",
                "1",
            ]
        )

    wsgi.run()


if __name__ == "__main__":
    main()
