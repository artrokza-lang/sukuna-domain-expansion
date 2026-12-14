"""Private timing state for the special hard-mode encounter."""


class HardRound:
    FIGHT_TIME = 30.0
    REST_TIME = 15.0
    OPEN_TIME = 8.0

    def __init__(self, start):
        self.rest_start = start + self.FIGHT_TIME
        self.rest_end = self.rest_start + self.REST_TIME
        self.open_until = None

    def open(self, now):
        if self.open_until is None and self.rest_start <= now < self.rest_end:
            self.open_until = now + self.OPEN_TIME
            return True
        return False

    def can_fire(self, now):
        return self.open_until is not None and now < self.open_until

    def quiet_until(self, now):
        if self.can_fire(now):
            return self.open_until
        if self.rest_start <= now < self.rest_end:
            return self.rest_end
        return now


def request_ashura(game, hazards, arrow, now):
    """Keep voice and keyboard requests on the identical gameplay path."""
    phase = game.hard_round
    if phase is not None:
        if game.state != "playing":
            return False
        if not phase.can_fire(now):
            hazards.enable_rapid(now)
            return False
    arrow.arm(now)
    return True


def enforce_phase(game, hazards, arrow, now):
    phase = game.hard_round
    if phase is None or game.state != "playing":
        return
    until = phase.quiet_until(now)
    if until > now:
        hazards.suppress(now, until - now)
    if arrow.state in ("armed", "ready") and not phase.can_fire(now):
        arrow.tick(max(now, arrow.deadline))


def resting_pose(game, now):
    """Show the special pose only while the opponent is actually resting."""
    phase = game.hard_round
    return game.state == "playing" and phase is not None and phase.quiet_until(now) > now
