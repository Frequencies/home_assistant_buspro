"""HDL dimmers: read-only diagnostics and editable per-channel settings."""

from .diagnostics import DimmerDiagnostics  # noqa: F401
from .settings import (  # noqa: F401
    CURVES,
    DimmerSettings,
    dimming_curve_field,
    fail_level_field,
    high_limit_field,
    low_limit_field,
    max_dimming_field,
    power_on_level_field,
)
