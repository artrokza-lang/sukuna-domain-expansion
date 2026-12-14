"""Round-local pause budget and a monotonic game clock."""

import time


class GameClock:
    def __init__(self, source=time.monotonic):
        self.source = source
        self.offset = 0.0
        self.frozen = None

    def now(self):
        return (self.source() if self.frozen is None else self.frozen) - self.offset

    def pause(self):
        if self.frozen is None:
            self.frozen = self.source()

    def resume(self):
        if self.frozen is not None:
            self.offset += self.source() - self.frozen
            self.frozen = None


class PauseBudget:
    def __init__(self):
        self.reset()

    def reset(self):
        self.used = 0
        self.active = False
        self.adapted = False
        self.notice_until = 0.0

    def open(self, now):
        if self.active:
            return False
        if self.used >= 2:
            self.notice_until = now + 2.5
            return False
        self.used += 1
        self.active = True
        return True

    def resume(self):
        if not self.active:
            return False
        self.active = False
        if self.used == 2 and not self.adapted:
            self.adapted = True
            return True
        return False
