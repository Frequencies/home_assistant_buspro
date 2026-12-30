"""The typed shape of one DEVICE_CATALOG entry."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeviceSpec:
    """Fixed, read-only facts about one catalog model.

    Every ``catalog/*.py`` table builds these instead of plain dicts, so
    consumers read attributes instead of string keys: a typo or a renamed
    field fails loudly (``AttributeError``) instead of a silent ``None``
    from ``dict.get``. A field meaningful to only one device kind (e.g.
    ``dimmer_settings``) simply keeps its default on every other kind
    rather than forcing all of them to declare it.
    """

    # Infrastructure models (gateway, logic controller) have a category
    # instead of a device_type; every other model has the reverse.
    device_type: str | None = None
    category: str | None = None

    # Fixed physical channels, or the upper bound when configurable_channels
    # lets the user/YAML pick the actual count instead.
    channels: int | None = None
    configurable_channels: bool = False
    # Multisensor/panel models addressed by named capability instead of a
    # numbered channel (e.g. "temperature", "motion").
    capabilities: tuple[str, ...] = ()

    # Mapped onto this device kind/profile without a capture validating
    # this exact model.
    generic: bool = False

    # Dimmer / fan / mixed-output.
    dimmable: bool = True
    dimmer_diagnostics: bool = False
    dimmer_settings: tuple[str, ...] | None = None
    # Mixed-output: fixed channel number -> "relay"/"dimmer" split.
    channel_types: dict[int, str] | None = None

    # Multisensor.
    profile: str | None = None
    motion_uv_switch: int | None = None
    sensor_settings: dict | None = None

    # Panel.
    panel_actions: bool = False
    button_count: int = 0
    panel_settings: dict | None = None
    granite_settings: dict | None = None
