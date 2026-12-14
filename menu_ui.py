"""Mouse-friendly full-screen menus and a paged in-game guide."""

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from functools import lru_cache
from pathlib import Path
from localization import font_at
from menu_data import GUIDE, menu_text, GUIDE_IMAGES

MASK_LABELS = {
    "ru": (
        "Подгонка маски",
        "Шире",
        "Уже",
        "Выше по размеру",
        "Ниже по размеру",
        "Левее",
        "Правее",
        "Вверх",
        "Вниз",
        "Сохранить",
        "Сбросить",
        "Пропустить",
    ),
    "en": (
        "Fit the mask",
        "Wider",
        "Narrower",
        "Taller",
        "Shorter",
        "Left",
        "Right",
        "Up",
        "Down",
        "Save",
        "Reset",
        "Skip",
    ),
    "ja": (
        "マスク調整",
        "幅を広げる",
        "幅を狭める",
        "縦に伸ばす",
        "縦に縮める",
        "左",
        "右",
        "上",
        "下",
        "保存",
        "リセット",
        "スキップ",
    ),
}
MASK_BUTTONS = (
    "wide",
    "narrow",
    "tall",
    "short",
    "left",
    "right",
    "up",
    "down",
    "save_mask",
    "reset_mask",
    "skip_mask",
)
FRAMING_TEXT = {
    "ru": (
        "Встань по центру. Голова и голени должны быть в кадре.",
        "Положение подходит. Можно начинать.",
    ),
    "en": ("Stand in the center. Keep your head and shins in frame.", "Framing is ready."),
    "ja": ("中央に立ち、頭からすねまで画面に入れてください。", "準備完了。"),
}

# Neutral outline used as a placement guide, in camera-relative coordinates.
BODY_OUTLINE = (
    (0.50, 0.11),
    (0.465, 0.13),
    (0.447, 0.19),
    (0.454, 0.24),
    (0.475, 0.27),
    (0.418, 0.30),
    (0.391, 0.36),
    (0.365, 0.57),
    (0.384, 0.62),
    (0.407, 0.58),
    (0.437, 0.43),
    (0.438, 0.58),
    (0.416, 0.87),
    (0.392, 0.92),
    (0.461, 0.92),
    (0.50, 0.67),
    (0.539, 0.92),
    (0.608, 0.92),
    (0.584, 0.87),
    (0.562, 0.58),
    (0.563, 0.43),
    (0.593, 0.58),
    (0.616, 0.62),
    (0.635, 0.57),
    (0.609, 0.36),
    (0.582, 0.30),
    (0.525, 0.27),
    (0.546, 0.24),
    (0.553, 0.19),
    (0.535, 0.13),
    (0.50, 0.11),
)


BODY_OUTLINE_ZOOM = 1.20 * 1.20
BODY_OUTLINE_HEAD_Y = 0.06


def scaled_body_outline():
    # Anchor at the head, not frame center, so the feet extend below the viewport.
    return tuple(
        (0.5 + (x - 0.5) * BODY_OUTLINE_ZOOM, BODY_OUTLINE_HEAD_Y + (y - 0.11) * BODY_OUTLINE_ZOOM)
        for x, y in BODY_OUTLINE
    )


@lru_cache(maxsize=24)
def guide_illustration(filename, width, height):
    """Scale the reference once per viewport, not every camera frame."""
    with Image.open(Path(__file__).with_name("guide_assets") / filename) as source:
        return ImageOps.contain(source.convert("RGB"), (width, height), Image.Resampling.LANCZOS)


class MenuUI:
    def __init__(self):
        self.buttons = {}

    def hit(self, x, y):
        return next(
            (k for k, (a, b, c, d) in self.buttons.items() if a <= x <= c and b <= y <= d), None
        )

    def mask_setup(self, panel_width, frame, lang, values):
        labels = MASK_LABELS[lang]
        h = frame.shape[0]
        panel = Image.new("RGB", (panel_width, h), (12, 14, 20))
        draw = ImageDraw.Draw(panel)
        self.buttons = {}
        draw.text(
            (panel_width / 2, h * 0.09),
            labels[0],
            font=font_at(max(12, h // 22), lang),
            anchor="mm",
            fill=(255, 204, 92),
        )
        draw.text(
            (panel_width / 2, h * 0.16),
            f"{values[0]:.0%} × {values[1]:.0%}",
            font=font_at(max(10, h // 31), lang),
            anchor="mm",
            fill="white",
        )
        for i, (action, label) in enumerate(zip(MASK_BUTTONS, labels[1:])):
            if i < 8:
                x = 0.04 + 0.47 * (i % 2)
                y = 0.22 + 0.105 * (i // 2)
                width = 0.45
                label = f"{i+1} {label}"
            else:
                x = 0.11
                y = 0.67 + 0.10 * (i - 8)
                width = 0.78
                label = f'{("Enter","R","S")[i-8]}  {label}'
            box = (
                round(x * panel_width),
                round(y * h),
                round((x + width) * panel_width),
                round((y + 0.08) * h),
            )
            self._button(draw, action, box, label, lang, max(10, h // 29))
        return np.concatenate((np.asarray(panel)[:, :, ::-1], frame), axis=1)

    def framing_preview(self, frame, lang, seconds, ready, full_body=True):
        self.buttons = {}
        h, w = frame.shape[:2]
        image = Image.fromarray(frame[:, :, ::-1])
        draw = ImageDraw.Draw(image)
        outline = [(round(x * w), round(y * h)) for x, y in scaled_body_outline()]
        if full_body:
            draw.line(outline, fill=(30, 30, 30), width=max(4, h // 75))
            draw.line(outline, fill="white", width=max(2, h // 150))
        font = font_at(max(12, h // 9), lang)
        draw.text(
            (w / 2, h * (0.085 if full_body else 0.5)),
            str(seconds),
            font=font,
            anchor="mm",
            fill="white",
            stroke_width=2,
            stroke_fill="black",
        )
        if not full_body:
            return np.asarray(image)[:, :, ::-1].copy()
        hint = FRAMING_TEXT[lang][int(ready)]
        size = max(10, h // 29)
        while size > 9 and font_at(size, lang).getlength(hint) > w - 16:
            size -= 1
        draw.text(
            (w / 2, h * 0.965),
            hint,
            font=font_at(size, lang),
            anchor="mm",
            fill="white",
            stroke_width=2,
            stroke_fill="black",
        )
        return np.asarray(image)[:, :, ::-1].copy()

    def _button(self, draw, key, box, label, lang, size):
        self.buttons[key] = box
        x0, y0, x1, y1 = box
        while size > 9 and font_at(size, lang).getlength(label) > x1 - x0 - 16:
            size -= 1
        draw.rounded_rectangle(box, radius=8, fill=(38, 42, 55), outline=(233, 177, 73), width=2)
        draw.text(
            ((x0 + x1) / 2, (y0 + y1) / 2),
            label,
            font=font_at(size, lang),
            anchor="mm",
            fill="white",
        )

    def render(
        self, canvas, screen, lang="ru", page=0, guide_parent="main", volume=1.0, strict=1.2
    ):
        h, w = canvas.shape[:2]
        image = Image.blend(
            Image.fromarray(canvas[:, :, ::-1]), Image.new("RGB", (w, h), (12, 14, 20)), 0.88
        )
        draw = ImageDraw.Draw(image)
        self.buttons = {}
        label = lambda k: menu_text(lang, k)
        if screen == "guide":
            title, paragraphs = GUIDE[lang][page]
        else:
            title = label(
                {
                    "language": "language",
                    "main": "title",
                    "mode": "mode",
                    "difficulty": "difficulty",
                    "paused": "pause",
                    "settings": "settings",
                }[screen]
            )
        draw.text(
            (w / 2, h * 0.075),
            title,
            font=font_at(max(16, round(h * 0.057)), lang),
            anchor="mm",
            fill=(255, 204, 92),
        )
        if screen == "guide":
            illustration = GUIDE_IMAGES.get(page)
            if illustration:
                picture = guide_illustration(illustration, round(w * 0.43), round(h * 0.63))
                image.paste(
                    picture,
                    (
                        round(w * 0.025 + (w * 0.43 - picture.width) / 2),
                        round(h * 0.15 + (h * 0.63 - picture.height) / 2),
                    ),
                )
                start_x, max_width = w * 0.49, w * 0.47
            else:
                start_x, max_width = w * 0.09, w * 0.82
            size = max(10, round(h * 0.039))
            while True:
                font = font_at(size, lang)
                lines = []
                for paragraph in paragraphs:
                    line = ""
                    words = list(paragraph) if lang == "ja" else paragraph.split()
                    for word in words:
                        candidate = line + ("" if lang == "ja" or not line else " ") + word
                        if line and font.getlength(candidate) > max_width:
                            lines.append(line)
                            line = word
                        else:
                            line = candidate
                    if line:
                        lines.append(line)
                    lines.append("")
                if len(lines) * size * 1.25 < h * 0.63 or size <= 9:
                    break
                size -= 1
            for i, line in enumerate(lines):
                draw.text((start_x, h * 0.16 + i * size * 1.25), line, font=font, fill="white")
            buttons = (
                ["back"]
                + (["next"] if page < len(GUIDE[lang]) - 1 else [])
                + ["close_guide"]
                + (["begin"] if guide_parent in ("mode", "difficulty") else [])
            )
            bw = min(w * 0.21, 250)
            gap = w * 0.025
            for i, key in enumerate(buttons):
                x = w / 2 - (len(buttons) * bw + (len(buttons) - 1) * gap) / 2 + i * (bw + gap)
                self._button(
                    draw,
                    key,
                    (round(x), round(h * 0.85), round(x + bw), round(h * 0.96)),
                    label(key),
                    lang,
                    max(12, round(h * 0.038)),
                )
            draw.text(
                (w * 0.94, h * 0.08),
                f"{page+1}/{len(GUIDE[lang])}",
                font=font_at(max(10, round(h * 0.032)), lang),
                anchor="mm",
                fill="white",
            )
        else:
            options = {
                "language": ["ru", "en", "ja"],
                "main": ["start", "settings", "guide", "exit"],
                "mode": ["classic", "full_body", "back"],
                "difficulty": ["easy", "medium", "hard", "back"],
                "paused": ["resume", "main", "exit", "guide"],
                "settings": [
                    "volume_up",
                    "volume_down",
                    "strict_up",
                    "strict_down",
                    "language",
                    "back",
                ],
            }[screen]
            names = {"ru": "Русский (1)", "en": "English (2)", "ja": "日本語 (3)"}
            start = 0.20 if screen != "settings" else 0.17
            step = 0.69 / len(options)
            for i, key in enumerate(options):
                y = (start + i * step) * h
                self._button(
                    draw,
                    key,
                    (round(w * 0.23), round(y), round(w * 0.77), round(y + step * h * 0.82)),
                    names.get(key) if screen == "language" else label(key),
                    key if screen == "language" else lang,
                    max(12, round(h * 0.043)),
                )
            if screen == "settings":
                draw.text(
                    (w / 2, h * 0.12),
                    f"{volume:.0%}  |  {strict:.2f}",
                    font=font_at(max(10, round(h * 0.03)), lang),
                    anchor="mm",
                    fill="white",
                )
        return np.asarray(image)[:, :, ::-1].copy()

    def pause_button(self, canvas, lang):
        h, w = canvas.shape[:2]
        x0, y0, x1, y1 = 8, round(h * 0.89), min(round(w * 0.24), round(h * 0.86)), h - 8
        image = Image.fromarray(canvas[y0 : y1 + 1, x0 : x1 + 1, ::-1].copy())
        draw = ImageDraw.Draw(image)
        self.buttons = {}
        self._button(
            draw,
            "pause",
            (0, 0, x1 - x0, y1 - y0),
            menu_text(lang, "round_menu"),
            lang,
            max(12, round(h * 0.034)),
        )
        self.buttons["pause"] = (x0, y0, x1, y1)
        canvas[y0 : y1 + 1, x0 : x1 + 1] = np.asarray(image)[:, :, ::-1]
        return canvas
