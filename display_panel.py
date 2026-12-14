"""Static left portrait beside the already-rendered camera image."""

from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
import numpy as np
from localization import tr, font_at, draw_label
from game_mode import CLASSIC, FULL_BODY


class CharacterPanel:
    def __init__(self, path=None):
        path = Path(path) if path else Path(__file__).with_name("mahoraga-animation.png")
        self.frames = []
        self.alphas = []
        with Image.open(path) as image:
            for i in range(getattr(image, "n_frames", 1)):
                image.seek(i)
                rgba = ImageOps.exif_transpose(image).convert("RGBA")
                self.frames.append(rgba.copy())
        # Only the initial frame is replaced; legacy animation remains intact.
        idle = Path(__file__).with_name("scenery") / "mahoraga_idle.png"
        if idle.is_file() and path.name == "mahoraga-animation.png":
            with Image.open(idle) as image:
                self.frames[0] = image.convert("RGBA")
        rest = idle.with_name("mahoraga_rest.png")
        self.rest_frame = None
        if rest.is_file() and path.name == "mahoraga-animation.png":
            with Image.open(rest) as image:
                self.rest_frame = image.convert("RGBA")
        self.alphas = [im.getchannel("A") for im in self.frames]
        # Fixed square left viewport; same width in both camera modes.
        self.image = Image.new("RGB", (314, 314))
        self.mode = FULL_BODY
        self._height = None
        self._resized_frames = {}
        self._resized_alphas = {}
        self._last_bg_key = None
        self._last_bg_panel = None
        self._hud_key = None
        self._hud_panel = None
        self._buttons = {}
        self._menu_cache = None
        self._mode_menu_cache = None

    def set_mode(self, mode):
        mode = mode or FULL_BODY
        if mode != self.mode:
            self.mode = mode
            self._height = None
            self._hud_key = None

    def _frame_key(self, frame_index, resting):
        return (
            -1
            if resting and self.rest_frame is not None
            else min(len(self.frames) - 1, max(0, frame_index))
        )

    def panel_at_height(self, height, frame_index=0, resting=False):
        if height != self._height:
            self._height = height
            self._resized_frames.clear()
            self._resized_alphas.clear()
            self._last_bg_key = None
        idx = self._frame_key(frame_index, resting)
        if idx not in self._resized_frames:
            im = self.rest_frame if idx == -1 else self.frames[idx]
            bbox = im.getchannel("A").point(lambda a: 255 if a > 48 else 0).getbbox()
            if bbox:
                im = im.crop(bbox)
            canvas = Image.new("RGBA", (height, height))
            w, h = im.size
            if self.mode == CLASSIC:
                # Head, shoulders, torso. Crop the lower body away.
                h_crop = max(1, round(h * 0.46))
                im = im.crop((0, 0, w, h_crop))
                scale = height * (0.88 if idx == -1 else 0.945) / h_crop
                rw, rh = round(w * scale), round(h_crop * scale)
                # New portrait has a long head appendage on the right.
                cx = 0.42 if idx in (0, -1) and h > w * 1.3 else 0.5
                x = round(height / 2 - rw * cx)
                y = height - rh
            else:
                scale = min(height * (0.87 if idx == -1 else 0.94) / h, height * 0.96 / w)
                rw, rh = max(1, round(w * scale)), max(1, round(h * scale))
                cx = 0.42 if idx in (0, -1) and h > w * 1.3 else 0.5
                x = max(0, min(height - rw, round(height / 2 - rw * cx)))
                y = height - rh - round(height * 0.025)
            canvas.paste(im.resize((max(1, rw), max(1, rh)), Image.Resampling.LANCZOS), (x, y))
            rgba = np.asarray(canvas, dtype=np.float32)
            alpha = rgba[:, :, 3] / 255
            self._resized_alphas[idx] = alpha
            self._resized_frames[idx] = (rgba[:, :, :3][:, :, ::-1] * alpha[..., None]).astype(
                np.uint8
            )
        return self._resized_frames[idx]

    def alpha_at_height(self, height, frame_index=0, resting=False):
        self.panel_at_height(height, frame_index, resting)
        return self._resized_alphas[self._frame_key(frame_index, resting)]

    def _with_game(self, panel, status, frame_index=0, lang="ru", dynamic=False, background=None):
        black, title, lines = status
        h, w = panel.shape[:2]
        key = (h, w, black, title, tuple(lines), frame_index, lang, id(background))
        self._buttons = self.button_boxes(w, h) if black and title else {}
        if not dynamic and key == self._hud_key:
            return self._hud_panel
        if black:
            image = (
                Image.new("RGB", (w, h))
                if background is None
                else Image.fromarray((background[:, :, ::-1] * 0.55).astype(np.uint8))
            )
        else:
            image = Image.fromarray(panel[:, :, ::-1].copy())
        draw = ImageDraw.Draw(image)
        font_path = Path(__file__).with_name("DejaVuSans-Bold.ttf")
        font = font_at(max(12, round(h * 0.032)), lang)
        pad = max(5, round(w * 0.04))
        wrapped = []
        for line in lines:
            current = ""
            for word in (line if lang == "ja" else line.split()):
                candidate = (current + ("" if lang == "ja" else " ") + word).strip()
                if current and draw.textlength(candidate, font=font) > w - 2 * pad:
                    wrapped.append(current)
                    current = word
                else:
                    current = candidate
            if current:
                wrapped.append(current)
        if wrapped:
            line_h = round(font.size * 1.35)
            draw.rectangle((0, 0, w, min(h, len(wrapped) * line_h + 2 * pad)), fill=(13, 13, 17))
            for i, line in enumerate(wrapped):
                draw.text((pad, pad + i * line_h), line, font=font, fill=(255, 206, 87))
        if title:
            size = max(12, round(h * 0.065))
            title_font = font_at(size, lang)
            while draw.textlength(title, font=title_font) > w - 2 * pad and size > 8:
                size -= 1
                title_font = font_at(size, lang)
            draw.text(
                (w / 2, h * 0.25 if self._buttons else h / 2),
                title,
                font=title_font,
                anchor="mm",
                fill="white",
                stroke_width=2,
                stroke_fill="black",
            )
        for mode, box in self._buttons.items():
            x0, y0, x1, y1 = box
            labels = (
                tr(lang, "restart"),
                tr(lang, "adapted" if mode == "adapted" else "fresh"),
                tr(lang, "mahoraga"),
            )
            size = max(8, round(h * 0.038))
            button_font = font_at(size, lang)
            while (
                max(draw.textlength(t, font=button_font) for t in labels) > x1 - x0 - 12
                or size * 3.6 > y1 - y0 - 6
            ) and size > 8:
                size -= 1
                button_font = font_at(size, lang)
            draw.rounded_rectangle(
                box,
                radius=max(3, round(h * 0.015)),
                fill=(45, 35, 19) if mode == "adapted" else (29, 34, 42),
                outline=(245, 192, 75) if mode == "adapted" else (130, 150, 185),
                width=2,
            )
            for i, label in enumerate(labels):
                draw.text(
                    ((x0 + x1) / 2, (y0 + y1) / 2 + (i - 1) * size * 1.14),
                    label,
                    font=button_font,
                    anchor="mm",
                    fill="white",
                )
        self._hud_key = None if dynamic else key
        self._hud_panel = np.asarray(image)[:, :, ::-1].copy()
        return self._hud_panel

    @staticmethod
    def button_boxes(w, h):
        return {
            "adapted": (round(w * 0.07), round(h * 0.40), round(w * 0.93), round(h * 0.59)),
            "fresh": (round(w * 0.07), round(h * 0.65), round(w * 0.93), round(h * 0.84)),
        }

    def button_at(self, x, y):
        for mode, (x0, y0, x1, y1) in self._buttons.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return mode
        return None

    def language_menu(self, camera_frame):
        h, w = self.panel_at_height(camera_frame.shape[0]).shape[:2]
        boxes = self.button_boxes(w, h)
        self._buttons = {"en": boxes["adapted"], "ru": boxes["fresh"]}
        if self._menu_cache is None or self._menu_cache[0] != (h, w):
            image = Image.new("RGB", (w, h), (10, 12, 18))
            draw = ImageDraw.Draw(image)
            font = font_at(max(12, round(h * 0.048)))
            draw.text(
                (w / 2, h * 0.20), "SUKUNA FIGHT", font=font, anchor="mm", fill=(255, 204, 92)
            )
            heading = font_at(max(10, round(h * 0.033)))
            draw.text(
                (w / 2, h * 0.28),
                "Choose language / Выбери язык",
                font=heading,
                anchor="mm",
                fill="white",
            )
            for mode, box in self._buttons.items():
                x0, y0, x1, y1 = box
                draw.rounded_rectangle(
                    box, radius=8, fill=(32, 38, 55), outline=(245, 192, 75), width=2
                )
                draw.text(
                    ((x0 + x1) / 2, (y0 + y1) / 2),
                    "English (1)" if mode == "en" else "Русский (2)",
                    font=font,
                    anchor="mm",
                    fill="white",
                )
            self._menu_cache = ((h, w), np.asarray(image)[:, :, ::-1].copy())
        return np.concatenate((self._menu_cache[1], camera_frame), axis=1)

    def mode_menu(self, camera_frame, lang="ru"):
        h, w = self.panel_at_height(camera_frame.shape[0]).shape[:2]
        boxes = self.button_boxes(w, h)
        self._buttons = {CLASSIC: boxes["adapted"], FULL_BODY: boxes["fresh"]}
        key = (h, w, lang)
        if self._mode_menu_cache is None or self._mode_menu_cache[0] != key:
            image = Image.new("RGB", (w, h), (10, 12, 18))
            draw = ImageDraw.Draw(image)

            def fitted(text, size, max_width):
                while size > 8 and font_at(size).getlength(text) > max_width:
                    size -= 1
                return font_at(size)

            title = tr(lang, "mode_select")
            draw.text(
                (w / 2, h * 0.25),
                title,
                font=fitted(title, max(12, round(h * 0.05)), w * 0.9),
                anchor="mm",
                fill=(255, 204, 92),
            )
            for mode, (x0, y0, x1, y1) in self._buttons.items():
                label = tr(lang, "mode_classic" if mode == CLASSIC else "mode_full")
                hint = tr(lang, "mode_classic_hint" if mode == CLASSIC else "mode_full_hint")
                draw.rounded_rectangle(
                    (x0, y0, x1, y1), radius=8, fill=(32, 38, 55), outline=(245, 192, 75), width=2
                )
                draw.text(
                    ((x0 + x1) / 2, y0 + (y1 - y0) * 0.35),
                    label,
                    font=fitted(label, max(10, round(h * 0.043)), x1 - x0 - 12),
                    anchor="mm",
                    fill="white",
                )
                draw.text(
                    ((x0 + x1) / 2, y0 + (y1 - y0) * 0.73),
                    hint,
                    font=fitted(hint, max(9, round(h * 0.029)), x1 - x0 - 12),
                    anchor="mm",
                    fill=(185, 195, 210),
                )
            self._mode_menu_cache = (key, np.asarray(image)[:, :, ::-1].copy())
        preview = camera_frame.copy()
        draw_label(
            preview, tr(lang, "mode_camera_hint"), y=0.92, color=(255, 255, 255), size_ratio=0.035
        )
        return np.concatenate((self._mode_menu_cache[1], preview), axis=1)

    def compose(
        self,
        camera_frame,
        game=None,
        now=None,
        frame_index=0,
        lang="ru",
        effects=None,
        background=None,
        resting=False,
    ):
        # Composition is only for display. Never pass the portrait to MediaPipe.
        panel = self.panel_at_height(camera_frame.shape[0], frame_index, resting)
        if background is not None:
            # Premultiplied sprite + a different slice of the same panorama.
            bg_key = (
                id(background),
                self.mode,
                camera_frame.shape[0],
                self._frame_key(frame_index, resting),
            )
            if bg_key != self._last_bg_key:
                alpha = self.alpha_at_height(camera_frame.shape[0], frame_index, resting)
                self._last_bg_panel = np.clip(
                    panel + background * (1 - alpha[..., None]), 0, 255
                ).astype(np.uint8)
                self._last_bg_key = bg_key
                self._hud_key = None
            panel = self._last_bg_panel
        dynamic = bool(effects and effects.mahoraga)
        if dynamic:
            panel = effects.draw_mahoraga(
                panel, self.alpha_at_height(camera_frame.shape[0], frame_index, resting), now
            )
        if game is not None:
            import time

            panel = self._with_game(
                panel,
                game.panel(time.monotonic() if now is None else now, lang),
                self._frame_key(frame_index, resting),
                lang,
                dynamic,
                background,
            )
        else:
            self._buttons = {}
        return np.concatenate((panel, camera_frame), axis=1)
