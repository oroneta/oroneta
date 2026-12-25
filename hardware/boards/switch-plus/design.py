"""Halt switch of the Plus: SCHEMATIC ONLY, no layout yet. The circuit of switch-6s with four transistors in parallel at each place instead of two."""
import importlib.util, os
from oro.kit import *
NAME, TITLE, REV, DATE = "switch-plus", "Oroneta Halt switch 6S for the Plus, schematic only", "A", "2026-12-24"
s = importlib.util.spec_from_file_location("switch6", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../switch-6s/design.py")); six = importlib.util.module_from_spec(s); s.loader.exec_module(six)


def schematic(): six.schematic(4)
