"""Arcade difficulty settings and an online next-command classifier."""

import numpy as np

from mahoraga_game import SLASH_TYPES

EASY, MEDIUM, HARD = "easy", "medium", "hard"
ATTACK_INTERVALS = {EASY: (1, 10), MEDIUM: (1, 8), HARD: (1, 2)}
COUNTER_DAMAGE = 3


class SlashBrain:
    """Small 8 → 12 → 4 neural network, trained on virtual command labels."""

    def __init__(self):
        self.labels = tuple(SLASH_TYPES)
        rng = np.random.default_rng(42)
        self.w1 = rng.normal(0, 0.25, (8, 12))
        self.b1 = np.zeros(12)
        self.w2 = rng.normal(0, 0.25, (12, 4))
        self.b2 = np.zeros(4)
        self.history = []
        self.examples = 0

    def observe(self, label):
        """Return the prediction made before observing and training on label."""
        if label not in self.labels:
            return None
        target = self.labels.index(label)
        prediction = None
        if len(self.history) == 2:
            x = np.zeros(8)
            x[self.history[0]] = 1
            x[4 + self.history[1]] = 1
            hidden = np.tanh(x @ self.w1 + self.b1)
            logits = hidden @ self.w2 + self.b2
            probs = np.exp(logits - logits.max())
            probs /= probs.sum()
            if self.examples >= 4:
                prediction = self.labels[int(probs.argmax())]
            error = probs.copy()
            error[target] -= 1
            grad_hidden = (self.w2 @ error) * (1 - hidden**2)
            rate = 0.3
            self.w2 -= rate * np.outer(hidden, error)
            self.b2 -= rate * error
            self.w1 -= rate * np.outer(x, grad_hidden)
            self.b1 -= rate * grad_hidden
            self.examples += 1
        self.history = (self.history + [target])[-2:]
        return prediction
