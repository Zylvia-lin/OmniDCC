# -*- coding: utf-8 -*-
"""Maya executes module userSetup scripts in each GUI version (Python 2/3)."""
from omnidcc_maya_bridge.startup import schedule as _omnidcc_maya_schedule

_omnidcc_maya_schedule()
