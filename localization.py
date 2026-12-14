"""UI strings only. Recognition event names remain language independent."""

from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

TEXT = {
    "mode_select": ("Выберите режим игры", "Choose game mode"),
    "mode_classic": ("Обычный (1)", "Classic (1)"),
    "mode_classic_hint": ("Кадр по пояс", "Waist-up framing"),
    "mode_full": ("В полный рост (2)", "Full body (2)"),
    "mode_full_hint": ("Весь силуэт в кадре", "Entire silhouette in frame"),
    "mode_camera_hint": (
        "Для режима 2 отойдите, чтобы быть видимым целиком",
        "For mode 2, step back until fully visible",
    ),
    "game_over": ("КОНЕЦ ИГРЫ", "GAME OVER"),
    "hp_empty": ("ХП закончились", "HP depleted"),
    "all_immune": ("Адаптировался ко всем техникам", "Adapted to all techniques"),
    "all_slashes": ("Адаптировался ко всем разрезам", "Adapted to all slashes"),
    "slashe_immune": ("Адаптировался к разрезам:", "Adapted to slashes:"),
    "horizontal": ("горизонтальный", "horizontal"),
    "vertical": ("вертикальный", "vertical"),
    "right": ("диагональный вправо", "right diagonal"),
    "left": ("диагональный влево", "left diagonal"),
    "retry": ("Повтор через {n} с", "Retry in {n} s"),
    "combo": (
        "Серия: {n}/{total} • видов: {types} (мин. 2)",
        "Combo: {n}/{total} • types: {types} (min. 2)",
    ),
    "ashura_immune": ("Адаптировался к Ашуре", "Adapted to Ashura"),
    "flash": ("Ашура 1/2: идёт вспышка", "Ashura 1/2: flash active"),
    "ashura_second": ("Вторая Ашура: {n} с", "Second Ashura: {n} s"),
    "domain_immune": ("Адаптировался к территории", "Adapted to Domain Expansion"),
    "domain_timer": ("Адаптация к территории: {n} с", "Domain adaptation: {n} s"),
    "sign": ("Покажи жест Энматэн (2 руки)", "Show Enmaten Sign (2 hands)"),
    "sign_full": ("Соедини ладони", "Bring palms together"),
    "dodge": ("Уклонился", "Dodged"),
    "reflected": ("Отразил", "Deflected"),
    "no_camera": ("Нет данных камеры", "No camera data"),
    "pause": ("ПАУЗА (P)", "PAUSED (P)"),
    "hp": ("ХП", "HP"),
    "restart": ("Начать заново", "Restart with"),
    "adapted": ("с адаптированным", "adapted"),
    "fresh": ("с изначальным", "original"),
    "mahoraga": ("Махарагой", "Mahoraga"),
    "domain_on": ("Территория активирована!", "Domain activated!"),
    "sign_first": ("Сначала сложи жест.", "Show the sign first."),
    "help": (
        "Q — выход. A — тест Ашуры. D — тест территории. R — перезапуск. P/Esc — пауза.",
        "Q — exit. A — Ashura test. D — domain test. R — restart. P/Esc — pause.",
    ),
}

JA = {
    "mode_select": "モードを選択",
    "mode_classic": "座ってプレイ (1)",
    "mode_classic_hint": "上半身を映す",
    "mode_full": "全身モード (2)",
    "mode_full_hint": "全身を映す",
    "mode_camera_hint": "全身が映る位置まで離れる",
    "game_over": "ゲーム終了",
    "hp_empty": "体力がなくなった",
    "all_immune": "全ての技に適応した",
    "all_slashes": "全ての斬撃に適応した",
    "slashe_immune": "適応した斬撃：",
    "horizontal": "水平",
    "vertical": "垂直",
    "right": "右斜め",
    "left": "左斜め",
    "retry": "{n} 秒後に再試行",
    "combo": "連続：{n}/{total}・種類：{types}（最低2）",
    "ashura_immune": "炎の矢に適応した",
    "flash": "炎の矢 1/2：光",
    "ashura_second": "2回目の矢：{n} 秒",
    "domain_immune": "領域に適応した",
    "domain_timer": "領域への適応：{n} 秒",
    "sign": "両手で印を結ぶ",
    "sign_full": "両手を近づける",
    "dodge": "回避",
    "reflected": "反射",
    "no_camera": "カメラデータなし",
    "pause": "一時停止",
    "hp": "HP",
    "restart": "再開",
    "adapted": "適応済みの",
    "fresh": "元の",
    "mahoraga": "魔虚羅",
    "domain_on": "領域展開！",
    "sign_first": "先に印を結ぶ",
    "help": "Q：終了、A：炎の矢、D：領域、R：再開、P/Esc：一時停止",
}
JA_LABELS = {
    "ASHURA ARMED": "炎の矢 準備",
    "BOOST": "強化",
    "ASHURA ARROW": "炎の矢",
    "SHOT": "発射",
    "ENHANCED SHOT": "強化発射",
    "HORIZONTAL SLASH": "水平斬撃",
    "VERTICAL SLASH": "垂直斬撃",
    "RIGHT DIAGONAL SLASH": "右斜め斬撃",
    "LEFT DIAGONAL SLASH": "左斜め斬撃",
}

LABELS = {
    "ASHURA ARMED": "АШУРА ГОТОВА",
    "BOOST": "УСИЛЕНИЕ",
    "ASHURA ARROW": "СТРЕЛА АШУРЫ",
    "SHOT": "ВЫСТРЕЛ",
    "ENHANCED SHOT": "УСИЛЕННЫЙ ВЫСТРЕЛ",
    "HORIZONTAL SLASH": "ГОРИЗОНТАЛЬНЫЙ РАЗРЕЗ",
    "VERTICAL SLASH": "ВЕРТИКАЛЬНЫЙ РАЗРЕЗ",
    "RIGHT DIAGONAL SLASH": "ДИАГОНАЛЬНЫЙ РАЗРЕЗ ВПРАВО",
    "LEFT DIAGONAL SLASH": "ДИАГОНАЛЬНЫЙ РАЗРЕЗ ВЛЕВО",
}


def tr(lang, key, **values):
    return (JA[key] if lang == "ja" else TEXT[key][1 if lang == "en" else 0]).format(**values)


def label_text(lang, label):
    return (
        JA_LABELS.get(label, label)
        if lang == "ja"
        else LABELS.get(label, label) if lang == "ru" else label
    )


@lru_cache(maxsize=24)
def font_at(size, lang="ru"):
    name = "NotoSansJP.otf" if lang == "ja" else "DejaVuSans-Bold.ttf"
    return ImageFont.truetype(str(Path(__file__).with_name(name)), size)


@lru_cache(maxsize=128)
def _label_image(text, size, color, max_width):
    lang = "ja" if any("\u3040" <= c <= "\u9fff" for c in text) else "ru"
    while size > 8 and font_at(size, lang).getlength(text) > max_width - 10:
        size -= 1
    font = font_at(size, lang)
    bbox = font.getbbox(text, stroke_width=2)
    image = Image.new("RGBA", (bbox[2] - bbox[0] + 4, bbox[3] - bbox[1] + 4))
    ImageDraw.Draw(image).text(
        (2 - bbox[0], 2 - bbox[1]),
        text,
        font=font,
        fill=(*color[::-1], 255),
        stroke_width=2,
        stroke_fill=(0, 0, 0, 255),
    )
    return np.asarray(image)


def draw_label(frame, text, *, y=0.13, color=(0, 140, 255), left=False, size_ratio=0.045):
    h, w = frame.shape[:2]
    if not text:
        return frame
    rgba = _label_image(text, max(10, round(h * size_ratio)), tuple(color), w - 10)
    rh, rw = rgba.shape[:2]
    x0 = max(0, min(w - rw, 10 if left else (w - rw) // 2))
    y0 = max(0, min(h - rh, round(h * y) - rh // 2))
    rh, rw = min(rh, h - y0), min(rw, w - x0)
    src = rgba[:rh, :rw]
    alpha = src[:, :, 3:4].astype(np.float32) / 255
    roi = frame[y0 : y0 + rh, x0 : x0 + rw]
    roi[:] = np.rint(roi * (1 - alpha) + src[:, :, :3][:, :, ::-1] * alpha).astype(np.uint8)
    return frame
