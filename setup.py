#!/usr/bin/env python3
"""Desktop files to install; everything else is in pyproject.toml."""
from setuptools import setup

APP_ID = "io.github.alihaydarsucu.GitHubPuller"

setup(
    data_files=[
        ("share/applications", [f"{APP_ID}.desktop"]),
        ("share/icons/hicolor/scalable/apps", [f"icons/{APP_ID}.svg"]),
        ("share/metainfo", [f"{APP_ID}.metainfo.xml"]),
    ],
)
