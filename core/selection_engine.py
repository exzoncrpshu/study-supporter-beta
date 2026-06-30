"""
Selection Engine — Intent-driven mouse selection detector.

Replaces the old heuristic (dx > 20 and dx > dy*1.5) with an
Intent Scoring Model that weighs distance, direction consistency,
and selection duration.

Popup fires only when intent_score > INTENT_THRESHOLD.
"""
import time
from dataclasses import dataclass, field


# ── Weights (tune these without changing logic) ───────────────────────────
DISTANCE_WEIGHT   = 0.35
STABILITY_WEIGHT  = 0.45
TIME_WEIGHT       = 0.20
INTENT_THRESHOLD  = 0.42   # 0..1 normalised score (Daha katı hale getirildi)


@dataclass
class _PressSample:
    x: float
    y: float
    t: float


@dataclass
class SelectionState:
    """Mutable state updated by the mouse hook thread."""
    press: _PressSample | None = None
    last_release_t: float = field(default_factory=lambda: 0.0)
    _double_click_gap: float = 0.35   # seconds (tightened to reduce false positives)


class SelectionEngine:
    """
    Thread-safe scorer.  Call record_press / score_release from the
    mouse hook thread.  Returns an (intent_score, is_double_click) tuple.
    """

    def __init__(self):
        self._state = SelectionState()

    def record_press(self, x: float, y: float):
        self._state.press = _PressSample(x, y, time.perf_counter())

    def score_release(self, x: float, y: float, modifier: float = 1.0) -> tuple[float, bool]:
        """
        Returns (intent_score, is_double_click).
        intent_score is in [0, 1].  Values above INTENT_THRESHOLD
        should trigger a translation attempt.
        """
        now   = time.perf_counter()
        press = self._state.press

        # ── Double-click detection ─────────────────────────────────────────
        gap = now - self._state.last_release_t
        self._state.last_release_t = now
        is_double = gap < self._state._double_click_gap

        if press is None:
            return (0.0, is_double)

        duration = max(now - press.t, 1e-6)   # seconds held down
        dx       = abs(x - press.x)
        dy       = abs(y - press.y)
        distance = (dx**2 + dy**2) ** 0.5

        # ── Component scores (each 0..1) ───────────────────────────────────

        # Jitter filter: if distance < 15 pixels, it's just an accidental slip, not a drag.
        if distance < 15:
            return (0.0, is_double)

        # 1. Distance: penalise tiny jitter; cap at 300px
        dist_score = min(distance / 300.0, 1.0)

        # 2. Stability: horizontal intent — is the drag mostly horizontal?
        #    score = 1 if purely horizontal, 0 if purely vertical.
        total = dx + dy + 1e-6
        stability_score = dx / total

        # 3. Duration: Quick swipe is intentional. Slow careful drag is manual copy/delete.
        if duration < 0.08:
            time_score = 0.0
        elif duration <= 0.8:
            time_score = 1.0  # Mükemmel akıcı çeviri kaydırması
        else:
            # Zaman uzadıkça niyet skoru düşer (Kullanıcı muhtemelen metin düzenliyor)
            time_score = max(1.0 - (duration - 0.8) * 0.8, 0.0)

        intent_score = (
            DISTANCE_WEIGHT  * dist_score
            + STABILITY_WEIGHT * stability_score
            + TIME_WEIGHT      * time_score
        ) * modifier

        return (intent_score, is_double)

    def should_trigger(self, x: float, y: float, modifier: float = 1.0) -> tuple[bool, bool]:
        """
        Convenience wrapper: returns (should_open_popup, is_double_click).
        """
        score, is_double = self.score_release(x, y, modifier)
        trigger = is_double or score >= INTENT_THRESHOLD
        return trigger, is_double
