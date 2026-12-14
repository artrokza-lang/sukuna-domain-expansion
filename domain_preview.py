"""Visual-only colour layer for the blurred camera background."""

import numpy as np

PREVIEW_RED_OPACITY = 0.35
PREVIEW_RED_BGR = (0, 0, 210)


def compose_preview(frame, blurred, person_mask, tint=True):
    mask = np.clip(person_mask, 0, 1).astype(np.float32, copy=False)[..., None]
    if tint:
        blurred = (
            blurred.astype(np.float32) * (1 - PREVIEW_RED_OPACITY)
            + np.array(PREVIEW_RED_BGR, dtype=np.float32) * PREVIEW_RED_OPACITY
        )
    return np.clip(frame * mask + blurred * (1 - mask), 0, 255).astype(np.uint8)
