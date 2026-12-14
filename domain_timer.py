"""Independent, monotonic timer for the domain visual overlay."""

DOMAIN_ATTACK_PAUSE = 15.0


class DomainTimer:
    def __init__(self, duration=20.0):
        self.duration = duration
        self.deadline = 0.0

    def activate(self, now, sign_active):
        if not sign_active:
            return False
        self.deadline = now + self.duration
        return True

    def active(self, now):
        return now < self.deadline


def activate_domain(timer, game, hazards, now, sign_active):
    """Activate the existing game effect and pause the surviving opponent."""
    if not timer.activate(now, sign_active):
        return False
    opened = game.domain(now)
    if game.hard_round is not None:
        if opened:
            hazards.suppress(now, game.hard_round.OPEN_TIME)
        return True
    if game.state == "playing" and game.domain_immune:
        hazards.suppress(now, DOMAIN_ATTACK_PAUSE)
    return True
