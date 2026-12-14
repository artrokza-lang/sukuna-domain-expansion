"""Shared camera inputs and lazy per-frame inference results.

Keep the original colour data separate from the rendered game image. Every
consumer sees the same camera frame, and segmentation is performed at most once.
"""


class FrameVision:
    def __init__(self, frame, segmentor):
        import cv2

        self.frame = frame
        self.rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.rgb.flags.writeable = False
        self._segmentor = segmentor
        self._mask = None
        self._mask_computed = False

    def camera_mask(self):
        """Return the raw confidence map; no display effects affect scoring."""
        if not self._mask_computed:
            self._mask_computed = True
            try:
                self._mask = self._segmentor.process(self.rgb).segmentation_mask
            except Exception:
                # A missing segmentation result is handled by the renderer.
                self._mask = None
        return self._mask
