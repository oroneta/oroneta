#!/usr/bin/env python3
"""Writes pluma.kicad_sch from tools/design.py"""
import design as d
from pluma import sch
sch.begin(d.NAME); d.schematic(); sch.end(d.TITLE, d.REV, d.DATE)
