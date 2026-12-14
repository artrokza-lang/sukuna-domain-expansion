"""Один голосовой поток для двух игровых команд."""

import json
import re
import threading
import time
from queue import SimpleQueue, Empty
from difflib import SequenceMatcher
from menu_data import MENU, menu_text

VOICE_MENU_KEYS = (
    "start",
    "settings",
    "guide",
    "exit",
    "pause",
    "resume",
    "main",
    "back",
    "next",
    "classic",
    "full_body",
    "easy",
    "medium",
    "hard",
    "language",
    "begin",
    "volume_up",
    "volume_down",
    "strict_up",
    "strict_down",
)


def match_command(text, lang="ru"):
    def norm(s):
        value = " ".join(re.findall(r"[\w]+", s.lower().replace("ё", "е"), flags=re.UNICODE))
        return value.replace(" ", "") if lang == "ja" else value

    phrase = norm(text)
    for key in VOICE_MENU_KEYS:
        if phrase == norm(menu_text(lang, key)):
            return key
    if lang == "en":
        return {"open": "ashura", "open up": "ashura", "domain expansion": "domain"}.get(phrase)
    if lang == "ja":
        return {
            "開": "ashura",
            "開け": "ashura",
            "ひらけ": "ashura",
            "かい": "ashura",
            "フーガ": "ashura",
            "ふうが": "ashura",
            "領域展開": "domain",
            "りょういきてんかい": "domain",
        }.get(phrase)

    def ratio(a, b):
        return 100 * SequenceMatcher(None, a, b).ratio()

    words = re.findall(r"[а-яё]+", text.lower().replace("ё", "е"))
    phrase = " ".join(words)
    if any(
        ratio(" ".join(words[i : i + 2]), "расширение территории") >= 76
        for i in range(len(words) - 1)
    ):
        return "domain"
    aliases = ("отворись", "отварись", "отверись", "отворися", "отворис", "откройсь", "отворисься")
    if any(len(word) >= 6 and max(ratio(word, x) for x in aliases) >= 82 for word in words):
        return "ashura"
    return None


class VoiceCommandListener:
    def __init__(
        self, model_path, trigger_phrase="расширение территории", threshold=65, *, lang="ru"
    ):
        import pyaudio
        import vosk

        self.model = vosk.Model(str(model_path))
        self.lang = lang
        self.rec = vosk.KaldiRecognizer(self.model, 16000)
        self.events = SimpleQueue()
        self.stop = threading.Event()
        self.last = {}
        self.p = pyaudio.PyAudio()
        try:
            self.stream = self.p.open(
                format=pyaudio.paInt16, channels=1, rate=16000, input=True, frames_per_buffer=4000
            )
        except Exception:
            self.p.terminate()
            raise
        self.thread = threading.Thread(target=self._listen, daemon=True)
        self.thread.start()

    def _listen(self):
        utterance_commands = set()
        while not self.stop.is_set():
            try:
                data = self.stream.read(2000, exception_on_overflow=False)
                final = self.rec.AcceptWaveform(data)
                result = json.loads(self.rec.Result() if final else self.rec.PartialResult())
                text = result.get("text" if final else "partial", "")
                command = match_command(text, self.lang)
                if command in VOICE_MENU_KEYS and not final:
                    command = None
                now = time.monotonic()
                if (
                    command
                    and command not in utterance_commands
                    and now - self.last.get(command, -100)
                    > (0.4 if command in VOICE_MENU_KEYS else 2)
                ):
                    self.last[command] = now
                    utterance_commands.add(command)
                    self.events.put(command)
                    print("Voice:", command, repr(text))
                if final:
                    utterance_commands.clear()
            except Exception as exc:
                if not self.stop.is_set():
                    print("Audio:", exc)
                break

    def consume_commands(self):
        commands = []
        while True:
            try:
                commands.append(self.events.get_nowait())
            except Empty:
                return commands

    def consume_trigger(self):
        return "domain" in self.consume_commands()

    def close(self):
        self.stop.set()
        self.stream.stop_stream()
        self.thread.join(timeout=1)
        self.stream.close()
        self.p.terminate()
