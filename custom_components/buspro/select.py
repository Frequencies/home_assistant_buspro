"""Select platform: configuration selects for HDL Buspro smart panels.

The entities live in ``panel_select.py``. This file only has to exist under
this name for Home Assistant. Because it is named like the standard library's
``select`` module, it steps aside when it is imported as top-level ``select``,
which happens whenever this directory is on ``sys.path`` (the test setup puts
it there so ``pybuspro`` can be imported directly).
"""

if __name__ == "select":
    import importlib.machinery
    import importlib.util
    import os
    import sys

    _here = os.path.dirname(os.path.abspath(__file__))
    _spec = importlib.machinery.PathFinder.find_spec(
        "select",
        [p for p in sys.path if os.path.abspath(p or os.curdir) != _here],
    ) or importlib.machinery.BuiltinImporter.find_spec("select")
    _stdlib = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_stdlib)
    sys.modules["select"] = _stdlib
else:
    from .panel_select import async_setup_entry  # noqa: F401
