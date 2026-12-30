from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

HotkeyEvent = Literal[
    "pressed",
    "released",
    "released_only_last_key",
    "hands_free_toggled",
    "hands_free_last_key_double",
    "settings_triggered",
]


@dataclass(frozen=True)
class HotkeyCallbacks:
    on_pressed: Callable[[], object]
    on_released: Callable[[], object]
    on_released_with_mods: Callable[[bool], object]
    on_hands_free_toggled: Callable[[], object]
    on_hands_free_last_key_double: Callable[[], object]
    on_settings_triggered: Callable[[], object]


def emit_hotkey_events(callbacks: HotkeyCallbacks, events: list[HotkeyEvent]) -> None:
    for event in events:
        if event == "pressed":
            callbacks.on_pressed()
        elif event == "released":
            callbacks.on_released_with_mods(False)
            callbacks.on_released()
        elif event == "released_only_last_key":
            callbacks.on_released_with_mods(True)
            callbacks.on_released()
        elif event == "hands_free_toggled":
            callbacks.on_hands_free_toggled()
        elif event == "hands_free_last_key_double":
            callbacks.on_hands_free_last_key_double()
        elif event == "settings_triggered":
            callbacks.on_settings_triggered()


@dataclass(frozen=True)
class ChordConfig:
    groups: list[frozenset[int]]
    settings_groups: list[frozenset[int]]
    hands_free_groups: list[frozenset[int]]
    hands_free_mode: str
    double_tap_seconds: float


class ChordTracker:
    def __init__(self, config: ChordConfig) -> None:
        self.groups = config.groups
        self.settings_groups = config.settings_groups
        self.hands_free_groups = config.hands_free_groups
        self.hands_free_mode = config.hands_free_mode
        self.double_tap_seconds = config.double_tap_seconds
        self.held: set[int] = set()
        self._active = False
        self._settings_active = False
        self._hands_free_active = False
        self._last_key_released_at: float | None = None

    def modifiers_held(self) -> bool:
        return len(self.groups) > 1 and all(
            group & self.held for group in self.groups[:-1]
        )

    def clear_held(self, now: float) -> list[HotkeyEvent]:
        self.held.clear()
        self._last_key_released_at = None
        return self.update(now=now)

    def _update_push_to_talk(
        self,
        now: float,
        trigger_code: int | None,
        *,
        is_down: bool,
    ) -> list[HotkeyEvent]:
        events: list[HotkeyEvent] = []
        is_active = bool(self.groups) and all(
            group & self.held for group in self.groups
        )
        mods_held = self.modifiers_held()
        last_group = self.groups[-1] if self.groups else frozenset()

        if is_active and not self._active:
            self._active = True
            events.append("pressed")
            is_double_tap = (
                self.hands_free_mode == "double_last_key"
                and mods_held
                and trigger_code in last_group
                and is_down
                and self._last_key_released_at is not None
                and now - self._last_key_released_at <= self.double_tap_seconds
            )
            if is_double_tap:
                self._last_key_released_at = None
                events.append("hands_free_last_key_double")
            return events

        if not is_active and self._active:
            self._active = False
            only_last_key = mods_held and trigger_code in last_group and not is_down
            self._last_key_released_at = (
                now
                if self.hands_free_mode == "double_last_key" and only_last_key
                else None
            )
            events.append("released_only_last_key" if only_last_key else "released")
            return events

        if not mods_held:
            self._last_key_released_at = None
        return events

    def _is_chord_active(self, groups: list[frozenset[int]]) -> bool:
        return bool(groups) and all(group & self.held for group in groups)

    def update(
        self,
        *,
        now: float,
        trigger_code: int | None = None,
        is_down: bool = False,
    ) -> list[HotkeyEvent]:
        events = self._update_push_to_talk(now, trigger_code, is_down=is_down)

        if self.hands_free_groups:
            is_hf_active = self._is_chord_active(self.hands_free_groups)
            if is_hf_active and not self._hands_free_active:
                self._hands_free_active = True
                events.append("hands_free_toggled")
            elif not is_hf_active and self._hands_free_active:
                self._hands_free_active = False

        is_settings_active = self._is_chord_active(self.settings_groups)
        if is_settings_active and not self._settings_active:
            self._settings_active = True
            events.append("settings_triggered")
        elif not is_settings_active and self._settings_active:
            self._settings_active = False

        return events
