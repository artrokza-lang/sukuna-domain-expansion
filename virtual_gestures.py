"""Simple full-body controls for the fictional AR effects."""

import math
from game_config import FULL_SEAL_DISTANCE


def palms_near(hand_results, pose_result, w, h):
    pose = getattr(pose_result, "pose_landmarks", None)
    if pose is None:
        return False
    lm = pose.landmark
    if min(lm[11].visibility, lm[12].visibility) < 0.45:
        return False

    def point(i):
        return (1 - lm[i].x, lm[i].y * h / w)

    span = math.dist(point(11), point(12))
    if span < 0.025:
        return False
    hands = getattr(hand_results, "multi_hand_landmarks", None) or []
    if len(hands) == 2:
        centers = [
            tuple(
                sum(
                    (p.x, p.y * h / w)[j]
                    for p in (
                        hand.landmark[0],
                        hand.landmark[5],
                        hand.landmark[9],
                        hand.landmark[17],
                    )
                )
                / 4
                for j in (0, 1)
            )
            for hand in hands
        ]
    elif min(lm[15].visibility, lm[16].visibility) >= 0.45:
        centers = []
        for wrist, index, pinky in ((15, 19, 17), (16, 20, 18)):
            if (
                min(lm[index].visibility, lm[pinky].visibility) >= 0.45
                and max(math.dist(point(wrist), point(i)) for i in (index, pinky)) < 0.8 * span
            ):
                centers.append(
                    tuple(sum(point(i)[j] for i in (wrist, index, pinky)) / 3 for j in (0, 1))
                )
            else:
                centers.append(point(wrist))
    else:
        return False
    return math.dist(*centers) <= FULL_SEAL_DISTANCE * span
