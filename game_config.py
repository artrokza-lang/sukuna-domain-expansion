"""User-adjustable recognition, audio and rendering settings."""

# Higher = stricter virtual gesture recognition (1.0 is the old threshold).
SLASH_STRICTNESS = 1.20
# Max separation of palm centres, as fraction of shoulder span (full-body mode).
FULL_SEAL_DISTANCE = 0.28
# Volume per event, 0.0–1.0.
PLAYER_SLASH_VOLUME = 0.55
MAHORAGA_VOLUME = 0.72
WHEEL_VOLUME = 0.70
ARROW_VOLUME = 0.65
EXPLOSION_VOLUME = 0.75
# More conservative silhouette border during Domain Expansion.
DOMAIN_MASK_THRESHOLD = 0.75
DOMAIN_EDGE_INSET = 1


# Optional camera/CPU tuning. One buffered frame reduces latency where supported.
CAMERA_BUFFER_SIZE = 1
# Use zero for OpenCV's default thread behaviour, or a positive CPU thread cap.
OPENCV_THREADS = 2
# Iris-specific landmark refinement is unnecessary for the three-point face decal.
FACE_REFINE_LANDMARKS = False
