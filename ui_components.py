"""Komponenty interfejsu, wizualizator audio oraz proceduralna Choinka Sukcesów."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

import pygame

from config import PALETTE, FontManager, clamp, lerp, lerp_color
from particles import GlowCache


def draw_rounded_glass(
    surface: pygame.Surface,
    rect: pygame.Rect,
    bg_color: Tuple[int, int, int] = PALETTE["glass_bg"],
    alpha: int = 200,
    border_color: Tuple[int, int, int] = PALETTE["glass_border"],
    border_alpha: int = 120,
    radius: int = 16,
    border_width: int = 1,
) -> None:
    """Rysuje półprzezroczystą kartę w stylu glassmorphism."""
    panel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel, (*bg_color, alpha), panel.get_rect(), border_radius=radius)
    if border_width > 0:
        pygame.draw.rect(
            panel,
            (*border_color, border_alpha),
            panel.get_rect(),
            width=border_width,
            border_radius=radius,
        )
    surface.blit(panel, rect.topleft)


class GlassButton:
    """Elegancki przycisk z płynną animacją podświetlenia i uniesienia."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        accent: Tuple[int, int, int] = PALETTE["gold"],
        filled: bool = False,
        font_size: int = 17,
    ) -> None:
        self.base_rect = rect.copy()
        self.label = label
        self.accent = accent
        self.filled = filled
        self.font_size = font_size
        self.hover = 0.0

    def update(self, dt: float, mouse_pos: Tuple[int, int]) -> bool:
        is_over = self.base_rect.collidepoint(mouse_pos)
        target = 1.0 if is_over else 0.0
        self.hover = lerp(self.hover, target, clamp(dt * 12.0))
        return is_over

    def hit_test(self, pos: Tuple[int, int]) -> bool:
        return self.base_rect.collidepoint(pos)

    def draw(self, surface: pygame.Surface, fonts: FontManager) -> None:
        lift = int(self.hover * 2)
        rect = self.base_rect.move(0, -lift)

        if self.filled:
            bg = lerp_color(self.accent, PALETTE["gold_bright"], self.hover * 0.45)
            draw_rounded_glass(
                surface,
                rect,
                bg_color=bg,
                alpha=245,
                border_color=PALETTE["gold_bright"],
                border_alpha=210,
                radius=12,
                border_width=2,
            )
            text_col = PALETTE["ink_dark"]
        else:
            bg = lerp_color(PALETTE["glass_bg"], self.accent, self.hover * 0.22)
            draw_rounded_glass(
                surface,
                rect,
                bg_color=bg,
                alpha=int(185 + 40 * self.hover),
                border_color=lerp_color(PALETTE["glass_border"], self.accent, 0.55 + 0.45 * self.hover),
                border_alpha=int(130 + 100 * self.hover),
                radius=12,
                border_width=1,
            )
            text_col = PALETTE["frost"]

        font = fonts.get("sans", self.font_size, bold=True)
        txt = font.render(self.label, True, text_col)
        surface.blit(txt, txt.get_rect(center=rect.center))


class AudioWidget:
    """Pigułka w prawym górnym rogu z wizualizatorem widma i przełącznikiem dźwięku."""

    def __init__(self, pos: Tuple[int, int]) -> None:
        self.rect = pygame.Rect(pos[0], pos[1], 195, 40)
        self.hover = False

    def hit_test(self, pos: Tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)

    def update(self, mouse_pos: Tuple[int, int]) -> None:
        self.hover = self.rect.collidepoint(mouse_pos)

    def draw(
        self,
        surface: pygame.Surface,
        fonts: FontManager,
        spectrum: List[float],
        muted: bool,
        audio_available: bool,
    ) -> None:
        draw_rounded_glass(
            surface,
            self.rect,
            bg_color=PALETTE["glass_bg"],
            alpha=215 if self.hover else 175,
            border_color=PALETTE["gold"] if self.hover else PALETTE["glass_border"],
            border_alpha=180 if self.hover else 110,
            radius=20,
        )

        # Paski wizualizatora audio
        bar_x0 = self.rect.x + 14
        base_y = self.rect.y + 28
        for idx, val in enumerate(spectrum[:10]):
            h = 3 if muted else max(3, int(val * 18))
            col = PALETTE["muted"] if muted else lerp_color(PALETTE["emerald"], PALETTE["gold_bright"], val)
            pygame.draw.rect(
                surface,
                col,
                pygame.Rect(bar_x0 + idx * 6, base_y - h, 4, h),
                border_radius=2,
            )

        status = "Dźwięk: WYŁ." if (muted or not audio_available) else "Audio: WŁ."
        font = fonts.get("sans", 13, bold=True)
        txt = font.render(status, True, PALETTE["gold_bright"] if not muted else PALETTE["muted"])
        surface.blit(txt, (self.rect.x + 84, self.rect.y + 11))


class TextInput:
    """Pole edycji tekstu UTF-8 (obsługa polskich znaków) dla trybu personalizacji."""

    def __init__(self, rect: pygame.Rect, label: str, text: str = "", max_len: int = 72) -> None:
        self.rect = rect
        self.label = label
        self.text = text
        self.max_len = max_len
        self.active = False
        self._cursor_t = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.active = self.rect.collidepoint(event.pos)
        elif self.active and event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_TAB):
                self.active = False
            elif event.unicode and ord(event.unicode) >= 32 and len(self.text) < self.max_len:
                self.text += event.unicode

    def update(self, dt: float) -> None:
        self._cursor_t += dt

    def draw(self, surface: pygame.Surface, fonts: FontManager) -> None:
        lbl_font = fonts.get("sans", 13, bold=True)
        lbl = lbl_font.render(self.label, True, PALETTE["gold_bright"])
        surface.blit(lbl, (self.rect.x, self.rect.y - 20))

        draw_rounded_glass(
            surface,
            self.rect,
            bg_color=(10, 20, 42),
            alpha=235,
            border_color=PALETTE["gold"] if self.active else PALETTE["glass_border"],
            border_alpha=230 if self.active else 110,
            radius=8,
            border_width=2 if self.active else 1,
        )

        txt_font = fonts.get("sans", 15)
        rendered = txt_font.render(self.text, True, PALETTE["frost"])
        # Przytnij tekst wizualnie od końca jeśli przekracza szerokość
        clip_rect = pygame.Rect(self.rect.x + 10, self.rect.y + 7, self.rect.width - 20, self.rect.height - 14)
        old_clip = surface.get_clip()
        surface.set_clip(clip_rect)
        text_x = clip_rect.x
        if rendered.get_width() > clip_rect.width:
            text_x = clip_rect.right - rendered.get_width()
        surface.blit(rendered, (text_x, self.rect.y + 9))

        if self.active and int(self._cursor_t * 2) % 2 == 0:
            cx = min(clip_rect.right - 2, text_x + rendered.get_width() + 2)
            pygame.draw.line(
                surface,
                PALETTE["gold_bright"],
                (cx, self.rect.y + 7),
                (cx, self.rect.bottom - 7),
                2,
            )
        surface.set_clip(old_clip)


@dataclass
class OrnamentSpot:
    index: int
    x: int
    y: int
    radius: int
    color: Tuple[int, int, int]


def draw_christmas_tree(
    surface: pygame.Surface,
    glow: GlowCache,
    cx: int,
    base_y: int,
    scale: float,
    progress: float,
    time_s: float,
    hovered_ornament: int = -1,
    selected_ornament: int = -1,
) -> List[OrnamentSpot]:
    """
    Rysuje proceduralną Choinkę Sukcesów z animowanymi światłami i 4 klikalnymi bombkami.
    progress in [0.0, 1.0] określa stopień rozświetlenia choinki.
    """
    progress = clamp(progress)
    tree_h = int(420 * scale)
    top_y = base_y - tree_h

    # Ciepła poświata pod całą choinką rosnąca wraz z postępem
    if progress > 0.05:
        glow.draw(
            surface,
            PALETTE["emerald"],
            (cx, base_y - tree_h * 0.45),
            int(210 * scale),
            max_alpha=int(75 * progress),
        )

    # Pień i ozdobna złota donica
    trunk_w = int(34 * scale)
    trunk_h = int(42 * scale)
    pygame.draw.rect(
        surface,
        (78, 48, 32),
        pygame.Rect(cx - trunk_w // 2, base_y - trunk_h + 12, trunk_w, trunk_h),
        border_radius=4,
    )
    pot_pts = [
        (cx - int(36 * scale), base_y + 10),
        (cx + int(36 * scale), base_y + 10),
        (cx + int(28 * scale), base_y + 44),
        (cx - int(28 * scale), base_y + 44),
    ]
    pygame.draw.polygon(surface, PALETTE["crimson_dark"], pot_pts)
    pygame.draw.polygon(surface, PALETTE["gold_deep"], pot_pts, 2)

    # 5 warstw gałęzi
    tiers = 5
    for tier in range(tiers):
        t_top = top_y + int((tier / tiers) * (tree_h * 0.72))
        t_bot = top_y + int(((tier + 1.32) / tiers) * (tree_h * 0.88))
        half_w = int((46 + tier * 38) * scale)
        shade = lerp_color(PALETTE["emerald_dark"], (28, 96, 70), progress * 0.6 + tier * 0.07)

        pts = [(cx, t_top), (cx - half_w, t_bot), (cx + half_w, t_bot)]
        pygame.draw.polygon(surface, shade, pts)
        # Lekka śnieżna krawędź gałązek
        pygame.draw.line(surface, (185, 218, 232), (cx - half_w, t_bot), (cx + half_w, t_bot), 2)

    # Girlandy i lampki (od dołu ku górze wraz z progress)
    light_colors = [PALETTE["gold_bright"], PALETTE["crimson"], PALETTE["aurora_cyan"], (255, 210, 130)]
    total_lights = 34
    lit_count = int(total_lights * progress)
    for i in range(total_lights):
        frac = i / max(total_lights - 1, 1)  # 0 = dół, 1 = góra
        ly = lerp(base_y - int(55 * scale), top_y + int(35 * scale), frac)
        half_span = (1.0 - frac) * 168 * scale + 14 * scale
        lx = cx + math.sin(i * 1.45) * half_span * 0.82
        col = light_colors[i % len(light_colors)]
        if i < lit_count:
            pulse = 0.65 + 0.35 * math.sin(time_s * 4.0 + i * 0.8)
            glow.draw(surface, col, (lx, ly), int(18 * scale), max_alpha=int(135 * pulse))
            pygame.draw.circle(surface, col, (int(lx), int(ly)), max(3, int(4.2 * scale)))
        else:
            pygame.draw.circle(surface, (42, 62, 78), (int(lx), int(ly)), max(2, int(3.0 * scale)))

    # 4 interaktywne bombki kamieni milowych B2B
    ornament_layout = [
        (-52, 0.72, PALETTE["crimson"]),
        (56, 0.60, PALETTE["gold"]),
        (-36, 0.44, PALETTE["aurora_cyan"]),
        (28, 0.28, (255, 138, 178)),
    ]
    spots: List[OrnamentSpot] = []
    for idx, (ox, y_frac, col) in enumerate(ornament_layout):
        px = int(cx + ox * scale)
        py = int(top_y + y_frac * tree_h)
        rad = int(14 * scale)
        is_active = progress >= (idx + 1) * 0.22 or progress >= 0.99
        is_hover = idx == hovered_ornament or idx == selected_ornament

        if is_active:
            pulse = 1.0 + (0.18 * math.sin(time_s * 5.0 + idx) if is_hover else 0.08 * math.sin(time_s * 2.5 + idx))
            glow_r = int((34 if is_hover else 24) * scale * pulse)
            glow.draw(surface, col, (px, py), glow_r, max_alpha=185 if is_hover else 115)
            pygame.draw.circle(surface, col, (px, py), rad + (2 if is_hover else 0))
            pygame.draw.circle(
                surface,
                PALETTE["frost"],
                (px - int(4 * scale), py - int(4 * scale)),
                max(2, int(4 * scale)),
            )
            ring_col = PALETTE["gold_bright"] if is_hover else PALETTE["gold"]
            pygame.draw.circle(surface, ring_col, (px, py), rad + (3 if is_hover else 0), 2)
        else:
            pygame.draw.circle(surface, (48, 68, 92), (px, py), rad - 2)
            pygame.draw.circle(surface, (90, 115, 145), (px, py), rad - 2, 1)

        spots.append(OrnamentSpot(index=idx, x=px, y=py, radius=rad + 6, color=col))

    # Gwiazda na szczycie choinki
    star_y = top_y - int(8 * scale)
    star_pts = []
    outer_r = 24 * scale * (1.0 + 0.12 * math.sin(time_s * 4.2) if progress >= 0.98 else 0.85)
    inner_r = outer_r * 0.44
    for k in range(10):
        ang = -math.pi / 2 + k * (math.pi / 5)
        r = outer_r if k % 2 == 0 else inner_r
        star_pts.append((cx + math.cos(ang) * r, star_y + math.sin(ang) * r))

    if progress >= 0.98:
        glow.draw(surface, PALETTE["gold_bright"], (cx, star_y), int(58 * scale), max_alpha=210)
        pygame.draw.polygon(surface, PALETTE["gold_bright"], star_pts)
        pygame.draw.polygon(surface, PALETTE["frost"], star_pts, 2)
    else:
        dim_col = lerp_color((75, 88, 112), PALETTE["gold"], progress * 0.7)
        pygame.draw.polygon(surface, dim_col, star_pts)

    return spots
