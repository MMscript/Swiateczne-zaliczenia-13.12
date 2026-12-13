"""Konfiguracja projektu, paleta kolorów, matematyka animacji i czcionki."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, Tuple

import pygame

APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"
EXPORTS_DIR = APP_DIR / "eksporty"

WIDTH = 1200
HEIGHT = 780
FPS = 60
APP_TITLE = "Zimowa Symfonia Partnerstwa — Interaktywna Karta Świąteczna B2B"

# Luksusowa paleta kolorów B2B (Granat nocy, Złoto szampana, Szmaragd, Karmazyn)
PALETTE = {
    "bg_top": (7, 15, 34),
    "bg_bottom": (19, 39, 76),
    "gold": (244, 203, 108),
    "gold_bright": (255, 232, 163),
    "gold_deep": (184, 134, 45),
    "crimson": (196, 44, 62),
    "crimson_dark": (132, 22, 38),
    "emerald": (46, 174, 128),
    "emerald_dark": (18, 72, 54),
    "aurora_cyan": (72, 218, 198),
    "aurora_violet": (122, 108, 228),
    "frost": (240, 246, 255),
    "muted": (176, 193, 222),
    "glass_bg": (16, 30, 58),
    "glass_border": (118, 152, 214),
    "envelope_body": (24, 46, 86),
    "envelope_flap": (32, 60, 110),
    "envelope_inner": (246, 240, 228),
    "ink_dark": (30, 38, 56),
}

DEFAULT_CONFIG: Dict[str, Any] = {
    "recipient_name": "Panie Marku",
    "recipient_company": "NovaTech Solutions Sp. z o.o.",
    "sender_name": "Zespół Studio Kreatywnego Lumina",
    "sender_tagline": "Projektowanie Doświadczeń Cyfrowych & Multimedia",
    "year_ending": "2026",
    "year_upcoming": "2027",
    "greeting_title": "Wesołych Świąt i Inspirującego Nowego Roku!",
    "greeting_lines": [
        "Dziękujemy za rok pełen zaufania, odważnych pomysłów",
        "i projektów, które wspólnie zamieniliśmy w sukces.",
        "Niech nadchodzące Święta przyniosą spokój oraz radość,",
        "a Nowy Rok 2027 zaowocuje kolejnymi przełomowymi realizacjami!",
    ],
    "milestones": [
        {
            "badge": "01 · ZAUFANIE",
            "title": "Fundament Partnerskich Relacji",
            "description": "12 miesięcy sprawnej komunikacji, wspólnych decyzji i wzajemnego wsparcia.",
        },
        {
            "badge": "02 · KREATYWNOŚĆ",
            "title": "Odważne Koncepcje Multimedialne",
            "description": "Kampanie i rozwiązania, które wyróżniły markę i przyciągnęły odbiorców.",
        },
        {
            "badge": "03 · JAKOŚĆ",
            "title": "Precyzja w Każdym Detalu",
            "description": "Dopracowane wdrożenia realizowane terminowo, z dbałością o estetykę.",
        },
        {
            "badge": "04 · WIZJA 2027",
            "title": "Nowe Horyzonty Współpracy",
            "description": "Ambitne cele na nadchodzący rok — gotowi na kolejne wspólne sukcesy!",
        },
    ],
}


def load_config() -> Dict[str, Any]:
    """Wczytuje konfigurację personalizacji z pliku JSON z bezpiecznym fallbackiem."""
    data = json.loads(json.dumps(DEFAULT_CONFIG))
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                for key, val in loaded.items():
                    data[key] = val
        except (OSError, json.JSONDecodeError):
            pass
    return data


def save_config(cfg: Dict[str, Any]) -> None:
    """Zapisuje aktualną personalizację kontrahenta do pliku config.json."""
    CONFIG_PATH.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


# --- Funkcje easingowe do płynnych animacji ---

def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(
    c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float
) -> Tuple[int, int, int]:
    t = clamp(t)
    return (
        int(lerp(c1[0], c2[0], t)),
        int(lerp(c1[1], c2[1], t)),
        int(lerp(c1[2], c2[2], t)),
    )


def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp(t)
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


class FontManager:
    """Zarządza czcionkami z pełną obsługą polskich znaków diakrytycznych."""

    def __init__(self) -> None:
        self._cache: Dict[Tuple[str, int, bool, bool], pygame.font.Font] = {}
        self.serif_path = self._find_font(["georgia", "palatino", "timesnewroman", "dejavuserif"])
        self.sans_path = self._find_font(["avenirnext", "helveticaneue", "arialunicode", "arial", "dejavusans"])
        self.mono_path = self._find_font(["menlo", "consolas", "couriernew", "dejavusansmono"])

    @staticmethod
    def _find_font(candidates: list[str]) -> str | None:
        for name in candidates:
            path = pygame.font.match_font(name)
            if path:
                return path
        return None

    def get(
        self,
        family: str,
        size: int,
        bold: bool = False,
        italic: bool = False,
    ) -> pygame.font.Font:
        key = (family, size, bold, italic)
        if key not in self._cache:
            path = {
                "serif": self.serif_path,
                "sans": self.sans_path,
                "mono": self.mono_path,
            }.get(family, self.sans_path)
            if path:
                font = pygame.font.Font(path, size)
                font.set_bold(bold)
                font.set_italic(italic)
            else:
                font = pygame.font.SysFont("arial", size, bold=bold, italic=italic)
            self._cache[key] = font
        return self._cache[key]
