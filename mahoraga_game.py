"""Deterministic rules for the fictional Mahoraga game. No camera dependency."""

import math
from localization import tr

SLASH_TYPES = {
    "HORIZONTAL SLASH": "горизонтальный",
    "VERTICAL SLASH": "вертикальный",
    "RIGHT DIAGONAL SLASH": "диагональный вправо",
    "LEFT DIAGONAL SLASH": "диагональный влево",
}

SLASH_COMBO_SIZE = 10
SLASH_GAP_SECONDS = 3.0
SLASH_RETRY_SECONDS = 1.0
DOMAIN_FIRST_SLASH_SECONDS = 20.0
DOMAIN_THREE_TYPES_SECONDS = 10.0
ASHURA_SECOND_SECONDS = 10.0


class MahoragaGame:
    def __init__(self):
        self.hard_round = None
        self.reset()

    def configure_difficulty(self, difficulty, now):
        from hard_round import HardRound

        self.hard_round = HardRound(now) if difficulty == "hard" else None

    def reset(self):
        self.state = "playing"
        self.loss_reason = None
        self.won_at = None
        self.winning_technique = None
        self.winning_slashes = frozenset()
        self.slash_combo = []
        self.last_slash = None
        self.slash_failures = 0
        self.slash_immune = set()
        self.retry_at = None
        self.domain_adapt_at = None
        self.domain_immune = False
        self.ashura_immune = False
        self.ashura_flash_end = None
        self.ashura_until = None

    def _win(self, now, technique):
        self.state = "won"
        self.won_at = now
        self.winning_technique = technique
        self.winning_slashes = frozenset(self.slash_combo) if technique == "slash" else frozenset()

    def restart(self, now, *, adapted=False):
        """Start a new round; only adaptation history and domain time carry over."""
        if not adapted:
            self.reset()
            return True
        if self.state != "won" or now < self.won_at:
            return False
        slash_immune = set(self.slash_immune)
        domain_immune = self.domain_immune
        ashura_immune = self.ashura_immune
        remaining = (
            max(0.0, self.domain_adapt_at - self.won_at)
            if self.domain_adapt_at is not None and not domain_immune
            else None
        )
        method = self.winning_technique
        if method == "domain":
            slash_immune.update(SLASH_TYPES)
            domain_immune = True
            remaining = None
        elif method == "slash":
            slash_immune.update(self.winning_slashes)
            if len(slash_immune) >= 3 and not domain_immune:
                remaining = (
                    min(remaining, DOMAIN_THREE_TYPES_SECONDS)
                    if remaining is not None
                    else DOMAIN_THREE_TYPES_SECONDS
                )
        elif method == "ashura":
            ashura_immune = True
        self.reset()
        self.slash_immune = slash_immune
        self.domain_immune = domain_immune
        self.ashura_immune = ashura_immune
        if remaining is not None:
            self.domain_adapt_at = now + remaining
        self.tick(now)
        return True

    def _check_loss(self):
        if (
            self.hard_round is None
            and self.state == "playing"
            and self.ashura_immune
            and self.domain_immune
            and self.slash_immune == set(SLASH_TYPES)
        ):
            self.state = "lost"
            self.loss_reason = "adaptation"

    def lose_hp(self):
        if self.state == "playing":
            self.state = "lost"
            self.loss_reason = "hp"

    def _fail_slashes(self, now):
        if not self.slash_combo:
            return
        self.slash_immune.update(self.slash_combo)
        self.slash_combo.clear()
        self.last_slash = None
        self.slash_failures += 1
        # Only the types actually used in a failed sequence become immune.
        self.retry_at = None if self.slash_immune == set(SLASH_TYPES) else now + SLASH_RETRY_SECONDS
        if len(self.slash_immune) >= 3 and not self.domain_immune:
            accelerated = now + DOMAIN_THREE_TYPES_SECONDS
            self.domain_adapt_at = (
                accelerated
                if self.domain_adapt_at is None
                else min(self.domain_adapt_at, accelerated)
            )

    def tick(self, now):
        if self.state != "playing":
            return
        if self.last_slash is not None and now >= self.last_slash + SLASH_GAP_SECONDS:
            self._fail_slashes(self.last_slash + SLASH_GAP_SECONDS)
        if self.ashura_until is not None and now > self.ashura_until:
            self.ashura_immune = True
            self.ashura_until = self.ashura_flash_end = None
        if self.domain_adapt_at is not None and now >= self.domain_adapt_at:
            self.domain_immune = True
        self._check_loss()

    def slash(self, kind, now):
        self.tick(now)
        if (
            self.state != "playing"
            or kind not in SLASH_TYPES
            or self.slash_immune == set(SLASH_TYPES)
        ):
            return False
        if self.domain_adapt_at is None and not self.domain_immune:
            self.domain_adapt_at = now + DOMAIN_FIRST_SLASH_SECONDS
        if self.retry_at is not None and now < self.retry_at:
            return False
        # Simultaneous recognitions count as one event, not a sequence.
        if self.last_slash is not None and now <= self.last_slash:
            return False
        if kind in self.slash_immune:
            # Ignore immune events entirely: neither count nor reset the timer.
            return False
        self.slash_combo.append(kind)
        self.last_slash = now
        if len(self.slash_combo) == SLASH_COMBO_SIZE:
            if self.hard_round is None and len(set(self.slash_combo)) >= 2:
                self._win(now, "slash")
            else:
                self._fail_slashes(now)
        return True

    def ashura(self, boosted, now, flash_end):
        self.tick(now)
        if self.state != "playing":
            return False
        if self.hard_round is not None:
            if boosted and self.hard_round.can_fire(now):
                self._win(now, "ashura")
                return True
            return False
        if self.slash_combo:
            self._fail_slashes(now)
        if self.ashura_immune:
            return False
        if self.ashura_until is not None:
            if boosted:
                return False
            if self.ashura_flash_end <= now <= self.ashura_until:
                self._win(now, "ashura")
                return True
            return False
        if boosted:
            self._win(now, "ashura")
        else:
            self.ashura_flash_end = max(now, flash_end)
            self.ashura_until = self.ashura_flash_end + ASHURA_SECOND_SECONDS
        return True

    def domain(self, now):
        self.tick(now)
        if self.state != "playing":
            return False
        if self.hard_round is not None:
            return self.hard_round.open(now)
        if self.domain_immune:
            return False
        self._win(now, "domain")
        return True

    def panel(self, now, lang="ru"):
        """Return (black background, centered end title, HUD lines)."""
        self.tick(now)
        if self.state == "won":
            return True, (tr(lang, "game_over") if now >= self.won_at + 3 else ""), []
        if self.state == "lost":
            return (
                False,
                tr(lang, "game_over"),
                [tr(lang, "hp_empty" if self.loss_reason == "hp" else "all_immune")],
            )
        lines = []
        if self.slash_immune == set(SLASH_TYPES):
            lines.append(tr(lang, "all_slashes"))
        elif self.slash_immune:
            lines.append(tr(lang, "slashe_immune"))
            lines.extend(
                tr(lang, label)
                for k, label in zip(SLASH_TYPES, ("horizontal", "vertical", "right", "left"))
                if k in self.slash_immune
            )
        if self.retry_at is not None and now < self.retry_at:
            lines.append(tr(lang, "retry", n=math.ceil(self.retry_at - now)))
        if self.hard_round is None and self.slash_combo:
            lines.append(
                tr(
                    lang,
                    "combo",
                    n=len(self.slash_combo),
                    total=SLASH_COMBO_SIZE,
                    types=len(set(self.slash_combo)),
                )
            )
        if self.ashura_immune:
            lines.append(tr(lang, "ashura_immune"))
        elif self.ashura_until is not None:
            if now < self.ashura_flash_end:
                lines.append(tr(lang, "flash"))
            else:
                lines.append(
                    tr(lang, "ashura_second", n=max(0, math.ceil(self.ashura_until - now)))
                )
        if self.domain_immune:
            lines.append(tr(lang, "domain_immune"))
        elif self.hard_round is None and self.domain_adapt_at is not None:
            lines.append(tr(lang, "domain_timer", n=math.ceil(self.domain_adapt_at - now)))
        return False, "", lines
