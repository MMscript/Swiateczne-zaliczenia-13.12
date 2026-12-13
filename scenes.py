"""Trzy akty interaktywnej kartki B2B + modal personalizacji dla kontrahenta."""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pygame

from audio_engine import AudioEngine
from config import (
    EXPORTS_DIR,
    HEIGHT,
    PALETTE,
    WIDTH,
    FontManager,
    clamp,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    lerp,
    lerp_color,
    save_config,
)
from export_bundle import export_email_package, sync_github_pages_index
from csv_manager import apply_contact_to_cfg, load_contacts
from particles import GlowCache, ParticleSystem
from ui_components import (
    GlassButton,
    OrnamentSpot,
    TextInput,
    draw_christmas_tree,
    draw_rounded_glass,
)


# ---------------------------------------------------------------------------
# AKT I: KOPERTA Z PIECZĘCIĄ LAKOWĄ
# ---------------------------------------------------------------------------

class EnvelopeScene:
    """Akt otwarcia: luksusowa koperta B2B z interaktywną pieczęcią lakową."""

    def __init__(self, cfg: Dict[str, Any], audio: AudioEngine, particles: ParticleSystem) -> None:
        self.cfg = cfg
        self.audio = audio
        self.particles = particles
        self.time = 0.0
        self.opening = False
        self.open_progress = 0.0
        self.done = False
        self.seal_hover = 0.0

        self.env_rect = pygame.Rect(WIDTH // 2 - 270, HEIGHT // 2 - 155, 540, 330)
        self.seal_center = (self.env_rect.centerx, self.env_rect.centery + 18)
        self.seal_radius = 38

        self.btn_personalize = GlassButton(
            pygame.Rect(24, 22, 235, 40),
            "Personalizuj dla kontrahenta",
            accent=PALETTE["aurora_cyan"],
            font_size=14,
        )
        self.btn_next_csv = GlassButton(
            pygame.Rect(270, 22, 210, 40),
            "Następny z bazy CSV >>",
            accent=PALETTE["gold"],
            font_size=14,
        )
        self.csv_contacts = load_contacts()
        self.csv_idx = 0
        self.request_personalize = False

    def reset(self) -> None:
        self.opening = False
        self.open_progress = 0.0
        self.done = False

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.btn_personalize.hit_test(event.pos) and not self.opening:
                self.audio.play_sfx("ui_click")
                self.request_personalize = True
                return

            if self.btn_next_csv.hit_test(event.pos) and not self.opening:
                self.audio.play_sfx("ornament")
                self.csv_contacts = load_contacts()
                if self.csv_contacts:
                    self.csv_idx = (self.csv_idx + 1) % len(self.csv_contacts)
                    apply_contact_to_cfg(self.cfg, self.csv_contacts[self.csv_idx])
                    save_config(self.cfg)
                    sync_github_pages_index(self.cfg)
                    self.particles.add_floating_text(
                        (self.env_rect.centerx, self.env_rect.top - 18),
                        f"CSV [{self.csv_contacts[self.csv_idx]['id']}]: {self.cfg['recipient_company']}",
                        PALETTE["aurora_cyan"],
                    )
                return

            if not self.opening:
                dx = event.pos[0] - self.seal_center[0]
                dy = event.pos[1] - self.seal_center[1]
                if dx * dx + dy * dy <= (self.seal_radius + 18) ** 2 or self.env_rect.collidepoint(event.pos):
                    self.opening = True
                    self.audio.start_ambient()
                    self.audio.play_sfx("seal_break")
                    self.audio.play_sfx("envelope_open", volume=0.65)
                    self.particles.emit_burst(
                        self.seal_center,
                        [PALETTE["gold_bright"], PALETTE["crimson"], PALETTE["frost"]],
                        count=42,
                        speed_range=(75, 250),
                    )
        elif event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN):
            if not self.opening:
                self.opening = True
                self.audio.start_ambient()
                self.audio.play_sfx("seal_break")
                self.particles.emit_burst(
                    self.seal_center,
                    [PALETTE["gold_bright"], PALETTE["crimson"], PALETTE["frost"]],
                    count=42,
                )

    def update(self, dt: float, mouse_pos: Tuple[int, int]) -> None:
        self.time += dt
        self.btn_personalize.update(dt, mouse_pos)
        self.btn_next_csv.update(dt, mouse_pos)

        dx = mouse_pos[0] - self.seal_center[0]
        dy = mouse_pos[1] - self.seal_center[1]
        over_seal = dx * dx + dy * dy <= (self.seal_radius + 16) ** 2
        self.seal_hover = lerp(self.seal_hover, 1.0 if over_seal else 0.0, clamp(dt * 10.0))

        if self.opening:
            self.open_progress += dt * 0.62
            if self.open_progress >= 1.25:
                self.done = True

    def draw(self, surface: pygame.Surface, fonts: FontManager, glow: GlowCache) -> None:
        # Nagłówek storytellingowy
        badge_font = fonts.get("mono", 13, bold=True)
        badge = badge_font.render(
            f"EDYCJA SPECJALNA B2B  ·  {self.cfg['year_ending']} / {self.cfg['year_upcoming']}",
            True,
            PALETTE["gold"],
        )
        surface.blit(badge, badge.get_rect(center=(WIDTH // 2, 74)))

        title_font = fonts.get("serif", 36, bold=True)
        title = title_font.render("Zimowa Symfonia Partnerstwa", True, PALETTE["frost"])
        surface.blit(title, title.get_rect(center=(WIDTH // 2, 114)))

        sub_font = fonts.get("sans", 16)
        sub = sub_font.render(
            f"Interaktywne podziękowanie za współpracę dla: {self.cfg['recipient_company']}",
            True,
            PALETTE["muted"],
        )
        surface.blit(sub, sub.get_rect(center=(WIDTH // 2, 150)))

        # Unoszenie koperty
        float_y = math.sin(self.time * 1.8) * 5.0
        env = self.env_rect.move(0, int(float_y))

        # Cień pod kopertą
        shadow = pygame.Surface((env.width + 40, env.height + 40), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 110), pygame.Rect(18, 22, env.width, env.height), border_radius=18)
        surface.blit(shadow, (env.x - 18, env.y - 12))

        # Wewnętrzna karta wyjeżdżająca po otwarciu
        slide_t = ease_out_cubic(clamp((self.open_progress - 0.25) / 0.7))
        if slide_t > 0.01:
            card_offset = int(slide_t * 115)
            card_rect = pygame.Rect(env.x + 26, env.y + 18 - card_offset, env.width - 52, env.height - 60)
            pygame.draw.rect(surface, PALETTE["envelope_inner"], card_rect, border_radius=12)
            pygame.draw.rect(surface, PALETTE["gold"], card_rect, width=2, border_radius=12)

            c_title = fonts.get("serif", 22, bold=True).render(
                "Rozświetlmy Choinkę Sukcesów!", True, PALETTE["ink_dark"]
            )
            c_sub = fonts.get("sans", 15).render(
                "Złap świąteczne wartości, aby skomponować kolędę...", True, (75, 88, 110)
            )
            surface.blit(c_title, c_title.get_rect(center=(card_rect.centerx, card_rect.y + 52)))
            surface.blit(c_sub, c_sub.get_rect(center=(card_rect.centerx, card_rect.y + 88)))

        # Korpus koperty
        pygame.draw.rect(surface, PALETTE["envelope_body"], env, border_radius=16)
        # Boczne i dolne fałdy koperty
        cx, cy = env.centerx, env.centery + 10
        pygame.draw.polygon(
            surface,
            (28, 54, 98),
            [env.bottomleft, env.topleft, (cx, cy)],
        )
        pygame.draw.polygon(
            surface,
            (28, 54, 98),
            [env.bottomright, env.topright, (cx, cy)],
        )
        pygame.draw.polygon(
            surface,
            (21, 42, 79),
            [env.bottomleft, env.bottomright, (cx, cy - 8)],
        )
        pygame.draw.rect(surface, PALETTE["gold_deep"], env, width=2, border_radius=16)

        # Adresowanie w dolnej części koperty
        to_lbl = fonts.get("serif", 20, bold=True).render(
            f"Dla: {self.cfg['recipient_name']}", True, PALETTE["gold_bright"]
        )
        comp_lbl = fonts.get("sans", 14).render(
            self.cfg["recipient_company"], True, PALETTE["frost"]
        )
        from_lbl = fonts.get("sans", 13).render(
            f"Od: {self.cfg['sender_name']}", True, PALETTE["muted"]
        )
        surface.blit(to_lbl, to_lbl.get_rect(center=(env.centerx, env.bottom - 88)))
        surface.blit(comp_lbl, comp_lbl.get_rect(center=(env.centerx, env.bottom - 62)))
        surface.blit(from_lbl, from_lbl.get_rect(center=(env.centerx, env.bottom - 32)))

        # Górna klapa koperty (animacja otwarcia)
        flap_t = ease_in_out_cubic(clamp(self.open_progress / 0.55))
        flap_tip_y = lerp(env.centery + 18, env.top - 125, flap_t)
        flap_pts = [env.topleft, env.topright, (env.centerx, int(flap_tip_y))]
        flap_col = PALETTE["envelope_flap"] if flap_t < 0.5 else (19, 37, 70)
        pygame.draw.polygon(surface, flap_col, flap_pts)
        pygame.draw.lines(surface, PALETTE["gold"], False, [env.topleft, (env.centerx, int(flap_tip_y)), env.topright], 2)

        # Pieczęć lakowa (znika po kliknięciu)
        if not self.opening:
            sc = (self.seal_center[0], int(self.seal_center[1] + float_y))
            pulse = 1.0 + 0.08 * math.sin(self.time * 3.5) + 0.1 * self.seal_hover
            glow.draw(
                surface,
                PALETTE["gold_bright"] if self.seal_hover > 0.3 else PALETTE["crimson"],
                sc,
                int(68 * pulse),
                max_alpha=int(130 + 70 * self.seal_hover),
            )
            r = int(self.seal_radius * (1.0 + 0.08 * self.seal_hover))
            pygame.draw.circle(surface, PALETTE["crimson_dark"], sc, r + 3)
            pygame.draw.circle(surface, PALETTE["crimson"], sc, r)
            pygame.draw.circle(surface, PALETTE["gold"], sc, r - 6, 2)

            initial = (self.cfg["sender_name"].strip()[:1] or "L").upper()
            ini_surf = fonts.get("serif", 28, bold=True).render(initial, True, PALETTE["gold_bright"])
            surface.blit(ini_surf, ini_surf.get_rect(center=sc))

            hint_alpha = int(185 + 65 * math.sin(self.time * 3.0))
            hint = fonts.get("sans", 15, bold=True).render(
                "Kliknij pieczęć lakową (lub naciśnij SPACJĘ), aby otworzyć kartę",
                True,
                PALETTE["gold_bright"],
            )
            hint.set_alpha(hint_alpha)
            surface.blit(hint, hint.get_rect(center=(WIDTH // 2, env.bottom + 54)))

        self.btn_personalize.draw(surface, fonts)
        self.btn_next_csv.draw(surface, fonts)


# ---------------------------------------------------------------------------
# AKT II: MINI-GRA B2B — ROZŚWIETL CHOINKĘ WSPÓLNYCH SUKCESÓW
# ---------------------------------------------------------------------------

@dataclass
class FallingItem:
    x: float
    y: float
    vy: float
    kind: str  # "gift" | "slip" | "star"
    label: str
    color: Tuple[int, int, int]
    rot: float
    rot_speed: float
    radius: float = 22.0


GIFT_VALUES = [
    ("Zaufanie", PALETTE["gold"]),
    ("Innowacja", PALETTE["aurora_cyan"]),
    ("Kreatywność", (255, 138, 178)),
    ("Terminowość", PALETTE["emerald"]),
    ("Jakość", PALETTE["gold_bright"]),
    ("Synergia", (166, 148, 255)),
    ("Partnerstwo", PALETTE["crimson"]),
    ("Wizja 2027", PALETTE["gold"]),
]

SLIP_LABELS = ["Poślizg", "Bug", "Opóźnienie", "Awaria"]


class MiniGameScene:
    """Mini-gra: łap wartości B2B saniami, komponując kolędę i rozświetlając choinkę."""

    TARGET_GIFTS = 8

    def __init__(self, cfg: Dict[str, Any], audio: AudioEngine, particles: ParticleSystem) -> None:
        self.cfg = cfg
        self.audio = audio
        self.particles = particles
        self.play_rect = pygame.Rect(40, 82, 760, HEIGHT - 110)

        self.btn_skip = GlassButton(
            pygame.Rect(24, 22, 190, 38),
            "Przejdź do finału >>",
            accent=PALETTE["gold"],
            font_size=14,
        )
        self.reset()

    def reset(self) -> None:
        self.time = 0.0
        self.player_x = float(self.play_rect.centerx)
        self.target_x = self.player_x
        self.player_y = float(HEIGHT - 96)
        self.sleigh_w = 122

        self.items: List[FallingItem] = []
        self.spawn_timer = 0.35
        self.gifts_caught = 0
        self.combo = 0
        self.score = 0
        self.tree_progress = 0.0
        self.star_spawned = False
        self.finale_triggered = False
        self.finale_delay = 0.0
        self.done = False
        self.shake = 0.0
        self.value_cursor = 0
        self.audio.reset_melody()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.btn_skip.hit_test(event.pos):
                self.audio.play_sfx("star_finale")
                self.done = True
                return
        elif event.type == pygame.MOUSEMOTION:
            if self.play_rect.left - 40 <= event.pos[0] <= self.play_rect.right + 40:
                self.target_x = clamp(
                    event.pos[0],
                    self.play_rect.left + self.sleigh_w // 2 + 12,
                    self.play_rect.right - self.sleigh_w // 2 - 12,
                )

    def _spawn_item(self) -> None:
        margin = 55
        x = random.uniform(self.play_rect.left + margin, self.play_rect.right - margin)
        if self.gifts_caught >= self.TARGET_GIFTS and not self.star_spawned:
            self.star_spawned = True
            self.items.append(
                FallingItem(
                    x=float(self.play_rect.centerx),
                    y=float(self.play_rect.top - 25),
                    vy=165.0,
                    kind="star",
                    label="Gwiazda Finału!",
                    color=PALETTE["gold_bright"],
                    rot=0.0,
                    rot_speed=1.6,
                    radius=28.0,
                )
            )
            self.particles.add_floating_text(
                (self.play_rect.centerx, self.play_rect.top + 80),
                "Złap Gwiazdę Betlejemską!",
                PALETTE["gold_bright"],
                duration=1.8,
            )
            return

        # 74% prezent wartości B2B, 26% zimowy poślizg
        if random.random() < 0.74:
            label, col = GIFT_VALUES[self.value_cursor % len(GIFT_VALUES)]
            self.value_cursor += 1
            self.items.append(
                FallingItem(
                    x=x,
                    y=float(self.play_rect.top - 20),
                    vy=random.uniform(175.0, 235.0) + self.gifts_caught * 6.0,
                    kind="gift",
                    label=label,
                    color=col,
                    rot=random.uniform(-0.2, 0.2),
                    rot_speed=random.uniform(-1.1, 1.1),
                    radius=22.0,
                )
            )
        else:
            self.items.append(
                FallingItem(
                    x=x,
                    y=float(self.play_rect.top - 20),
                    vy=random.uniform(195.0, 260.0),
                    kind="slip",
                    label=random.choice(SLIP_LABELS),
                    color=(122, 146, 178),
                    rot=0.0,
                    rot_speed=random.uniform(-2.0, 2.0),
                    radius=20.0,
                )
            )

    def update(self, dt: float, mouse_pos: Tuple[int, int]) -> None:
        self.time += dt
        self.btn_skip.update(dt, mouse_pos)
        self.shake = max(0.0, self.shake - dt * 28.0)

        # Sterowanie klawiaturą jako alternatywa dla myszy
        keys = pygame.key.get_pressed()
        move_dir = 0.0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            move_dir -= 1.0
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            move_dir += 1.0
        if move_dir != 0.0:
            self.target_x = clamp(
                self.target_x + move_dir * 540.0 * dt,
                self.play_rect.left + self.sleigh_w // 2 + 12,
                self.play_rect.right - self.sleigh_w // 2 - 12,
            )

        self.player_x = lerp(self.player_x, self.target_x, clamp(dt * 14.0))

        # Płynne rozświetlanie choinki
        target_prog = clamp(self.gifts_caught / self.TARGET_GIFTS)
        if self.finale_triggered:
            target_prog = 1.0
        self.tree_progress = lerp(self.tree_progress, target_prog, clamp(dt * 4.5))

        if self.finale_triggered:
            self.finale_delay += dt
            if self.finale_delay >= 1.25:
                self.done = True
            return

        # Spawnowanie obiektów
        self.spawn_timer -= dt
        if self.spawn_timer <= 0.0 and not self.star_spawned:
            self._spawn_item()
            self.spawn_timer = random.uniform(0.72, 1.05)

        catcher_rect = pygame.Rect(
            int(self.player_x - self.sleigh_w // 2),
            int(self.player_y - 18),
            self.sleigh_w,
            34,
        )

        # Ślad złotych iskier pod saniami
        if random.random() < 0.45:
            self.particles.emit_trail(
                (self.player_x + random.uniform(-35, 35), self.player_y + 14),
                PALETTE["gold"],
                count=1,
            )

        remaining: List[FallingItem] = []
        for item in self.items:
            item.y += item.vy * dt
            item.rot += item.rot_speed * dt

            item_rect = pygame.Rect(
                int(item.x - item.radius),
                int(item.y - item.radius),
                int(item.radius * 2),
                int(item.radius * 2),
            )
            if catcher_rect.colliderect(item_rect):
                if item.kind == "gift":
                    self.gifts_caught = min(self.TARGET_GIFTS, self.gifts_caught + 1)
                    self.combo += 1
                    self.score += 100 * self.combo
                    self.audio.play_next_carol_note()
                    self.particles.emit_burst(
                        (item.x, item.y),
                        [item.color, PALETTE["gold_bright"], PALETTE["frost"]],
                        count=26,
                    )
                    bonus_txt = f"+{item.label}!" if self.combo < 2 else f"+{item.label}! (x{self.combo})"
                    self.particles.add_floating_text((item.x, item.y - 18), bonus_txt, item.color)
                    if self.gifts_caught >= self.TARGET_GIFTS and not self.star_spawned:
                        self._spawn_item()  # od razu ześlij Gwiazdę Finału
                elif item.kind == "slip":
                    self.combo = 0
                    self.score = max(0, self.score - 50)
                    self.shake = 7.0
                    self.audio.play_sfx("oops")
                    self.particles.emit_burst(
                        (item.x, item.y),
                        [(150, 175, 205), PALETTE["frost"]],
                        count=16,
                    )
                    self.particles.add_floating_text(
                        (item.x, item.y - 16), f"-{item.label}", (255, 130, 140)
                    )
                elif item.kind == "star":
                    self.finale_triggered = True
                    self.score += 500
                    self.audio.play_sfx("star_finale")
                    self.particles.emit_burst(
                        (item.x, item.y),
                        [PALETTE["gold_bright"], PALETTE["emerald"], PALETTE["crimson"]],
                        count=64,
                        speed_range=(90, 320),
                    )
                    self.particles.add_floating_text(
                        (item.x, item.y - 24),
                        "Choinka Sukcesów Rozświetlona!",
                        PALETTE["gold_bright"],
                        duration=1.6,
                    )
                continue

            if item.y < self.play_rect.bottom + 25:
                remaining.append(item)
            elif item.kind == "star" and not self.finale_triggered:
                # Gdyby gracz ominął gwiazdę, ześlij ją ponownie
                item.y = float(self.play_rect.top - 20)
                remaining.append(item)
        self.items = remaining

    def draw(self, surface: pygame.Surface, fonts: FontManager, glow: GlowCache) -> None:
        ox = int(random.uniform(-self.shake, self.shake)) if self.shake > 0.2 else 0
        oy = int(random.uniform(-self.shake, self.shake)) if self.shake > 0.2 else 0

        # Panel gry
        play_draw = self.play_rect.move(ox, oy)
        draw_rounded_glass(surface, play_draw, alpha=140, radius=20)

        # Prawy panel z rosnącym blaskiem Choinki Sukcesów
        tree_panel = pygame.Rect(822, 82, 338, HEIGHT - 110)
        draw_rounded_glass(surface, tree_panel, alpha=165, border_color=PALETTE["gold"], border_alpha=95, radius=20)

        p_title = fonts.get("serif", 20, bold=True).render(
            "Choinka Sukcesów", True, PALETTE["gold_bright"]
        )
        surface.blit(p_title, p_title.get_rect(center=(tree_panel.centerx, tree_panel.y + 32)))

        pct = int(round(self.tree_progress * 100))
        p_sub = fonts.get("sans", 14).render(
            f"Energia partnerstwa: {pct}%  ({self.gifts_caught}/{self.TARGET_GIFTS})",
            True,
            PALETTE["frost"],
        )
        surface.blit(p_sub, p_sub.get_rect(center=(tree_panel.centerx, tree_panel.y + 60)))

        # Pasek postępu pod napisem
        bar_bg = pygame.Rect(tree_panel.x + 36, tree_panel.y + 78, tree_panel.width - 72, 10)
        pygame.draw.rect(surface, (28, 46, 78), bar_bg, border_radius=5)
        if self.tree_progress > 0.01:
            fill_w = max(8, int(bar_bg.width * self.tree_progress))
            pygame.draw.rect(
                surface,
                lerp_color(PALETTE["emerald"], PALETTE["gold_bright"], self.tree_progress),
                pygame.Rect(bar_bg.x, bar_bg.y, fill_w, bar_bg.height),
                border_radius=5,
            )

        draw_christmas_tree(
            surface,
            glow,
            cx=tree_panel.centerx,
            base_y=tree_panel.bottom - 90,
            scale=0.82,
            progress=self.tree_progress,
            time_s=self.time,
        )

        tip = fonts.get("sans", 13).render(
            "Każdy złapany prezent gra nutę kolędy!", True, PALETTE["muted"]
        )
        surface.blit(tip, tip.get_rect(center=(tree_panel.centerx, tree_panel.bottom - 26)))

        # Górny pasek stanu gry
        hud = fonts.get("sans", 16, bold=True).render(
            f"Sterowanie: Mysz lub A / D / Strzałki   |   Wynik: {self.score}   |   Combo: x{max(1, self.combo)}",
            True,
            PALETTE["frost"],
        )
        surface.blit(hud, (238, 30))
        self.btn_skip.draw(surface, fonts)

        # Rysuj spadające obiekty
        lbl_font = fonts.get("sans", 12, bold=True)
        for item in self.items:
            ix, iy = int(item.x + ox), int(item.y + oy)
            if item.kind == "gift":
                glow.draw(surface, item.color, (ix, iy), 32, max_alpha=110)
                box = pygame.Rect(ix - 17, iy - 17, 34, 34)
                pygame.draw.rect(surface, item.color, box, border_radius=7)
                pygame.draw.rect(surface, PALETTE["gold_bright"], box, width=2, border_radius=7)
                # Wstążka
                pygame.draw.line(surface, PALETTE["gold_bright"], (ix, box.top + 2), (ix, box.bottom - 2), 3)
                pygame.draw.line(surface, PALETTE["gold_bright"], (box.left + 2, iy), (box.right - 2, iy), 3)
                tag = lbl_font.render(item.label, True, PALETTE["frost"])
                surface.blit(tag, tag.get_rect(center=(ix, iy - 27)))
            elif item.kind == "slip":
                glow.draw(surface, (110, 140, 185), (ix, iy), 24, max_alpha=70)
                pygame.draw.circle(surface, (82, 98, 126), (ix - 7, iy + 2), 11)
                pygame.draw.circle(surface, (96, 114, 145), (ix + 7, iy + 2), 11)
                pygame.draw.circle(surface, (112, 130, 162), (ix, iy - 6), 12)
                tag = lbl_font.render(item.label, True, (255, 160, 170))
                surface.blit(tag, tag.get_rect(center=(ix, iy - 25)))
            elif item.kind == "star":
                glow.draw(surface, PALETTE["gold_bright"], (ix, iy), 54, max_alpha=195)
                pts = []
                for k in range(10):
                    ang = -math.pi / 2 + k * (math.pi / 5) + item.rot
                    r = 26 if k % 2 == 0 else 11
                    pts.append((ix + math.cos(ang) * r, iy + math.sin(ang) * r))
                pygame.draw.polygon(surface, PALETTE["gold_bright"], pts)
                pygame.draw.polygon(surface, PALETTE["frost"], pts, 2)
                tag = lbl_font.render(item.label, True, PALETTE["gold_bright"])
                surface.blit(tag, tag.get_rect(center=(ix, iy - 34)))

        # Sanie / kosz prezentowy gracza
        px = int(self.player_x + ox)
        py = int(self.player_y + oy)
        glow.draw(surface, PALETTE["gold"], (px, py), 56, max_alpha=85)

        sleigh_pts = [
            (px - self.sleigh_w // 2, py - 10),
            (px + self.sleigh_w // 2, py - 10),
            (px + self.sleigh_w // 2 - 14, py + 14),
            (px - self.sleigh_w // 2 + 14, py + 14),
        ]
        pygame.draw.polygon(surface, PALETTE["crimson"], sleigh_pts)
        pygame.draw.polygon(surface, PALETTE["gold_bright"], sleigh_pts, 2)
        # Płozy
        pygame.draw.line(
            surface,
            PALETTE["gold"],
            (px - self.sleigh_w // 2 + 8, py + 20),
            (px + self.sleigh_w // 2 - 8, py + 20),
            3,
        )


# ---------------------------------------------------------------------------
# AKT III: SCENA FINAŁOWA — CHOINKA, FAJERWERKI, BOMBKI B2B, EKSPORT PNG
# ---------------------------------------------------------------------------

class FinaleScene:
    """Interaktywny finał: choinka w pełnym blasku, fajerwerki, kamienie milowe i karta życzeń."""

    def __init__(self, cfg: Dict[str, Any], audio: AudioEngine, particles: ParticleSystem) -> None:
        self.cfg = cfg
        self.audio = audio
        self.particles = particles
        self.time = 0.0
        self.fw_timer = 0.6
        self.selected_milestone = 0
        self.hovered_ornament = -1
        self.ornaments: List[OrnamentSpot] = []

        self.type_chars = 0.0
        self.last_tick_char = 0
        self.toast_text = ""
        self.toast_timer = 0.0

        self.request_replay = False
        self.request_personalize = False

        # Przyciski dolnego paska
        self.btn_fw = GlassButton(
            pygame.Rect(28, HEIGHT - 62, 175, 42), "Wystrzel fajerwerk", accent=PALETTE["crimson"], filled=False, font_size=14
        )
        self.btn_export = GlassButton(
            pygame.Rect(215, HEIGHT - 62, 155, 42), "Zapisz PNG", accent=PALETTE["gold"], filled=False, font_size=14
        )
        self.btn_mail = GlassButton(
            pygame.Rect(382, HEIGHT - 62, 238, 42), "Eksport na maila (GIF+EML)", accent=PALETTE["gold"], filled=True, font_size=14
        )
        self.btn_personalize = GlassButton(
            pygame.Rect(632, HEIGHT - 62, 145, 42), "Personalizuj", accent=PALETTE["aurora_cyan"], font_size=14
        )
        self.btn_replay = GlassButton(
            pygame.Rect(789, HEIGHT - 62, 165, 42), "Zagraj ponownie", accent=PALETTE["emerald"], font_size=14
        )

        self.buttons = [self.btn_fw, self.btn_export, self.btn_mail, self.btn_personalize, self.btn_replay]

    def reset(self) -> None:
        self.time = 0.0
        self.fw_timer = 0.4
        self.type_chars = 0.0
        self.last_tick_char = 0
        self.toast_text = ""
        self.toast_timer = 0.0
        # Powitalna salwa fajerwerków
        for rx in (240, 560, 880):
            self.particles.launch_firework(rx, random.uniform(110, 210))
        self.audio.play_sfx("fw_launch", volume=0.5)

    def _full_greeting_text(self) -> str:
        return "\n".join(self.cfg.get("greeting_lines", []))

    def handle_event(self, event: pygame.event.Event, screen_surface: pygame.Surface, fonts: FontManager, glow: GlowCache, backdrop_draw_fn) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.btn_fw.hit_test(event.pos):
                self.audio.play_sfx("fw_launch", volume=0.7)
                for _ in range(2):
                    self.particles.launch_firework(
                        random.uniform(160, WIDTH - 160), random.uniform(95, 240)
                    )
                return

            if self.btn_export.hit_test(event.pos):
                self.audio.play_sfx("ui_click")
                saved_path = self._export_keepsake_png(screen_surface, fonts, glow, backdrop_draw_fn)
                self.toast_text = f"Zapisano PNG: eksporty/{saved_path.name}"
                self.toast_timer = 4.0
                return

            if self.btn_mail.hit_test(event.pos):
                self.audio.play_sfx("ornament")
                _, gif_p, eml_p = self._export_mail_bundle(fonts, glow, backdrop_draw_fn)
                self.toast_text = f"Gotowe! Zapisano index.html, {gif_p.name} i {eml_p.name}"
                self.toast_timer = 5.0
                return

            if self.btn_personalize.hit_test(event.pos):
                self.audio.play_sfx("ui_click")
                self.request_personalize = True
                return

            if self.btn_replay.hit_test(event.pos):
                self.audio.play_sfx("ui_click")
                self.request_replay = True
                return

            # Sprawdź kliknięcie bombki na choince
            for spot in self.ornaments:
                dx = event.pos[0] - spot.x
                dy = event.pos[1] - spot.y
                if dx * dx + dy * dy <= (spot.radius + 6) ** 2:
                    self.selected_milestone = spot.index
                    self.audio.play_sfx("ornament")
                    self.particles.emit_burst(
                        (spot.x, spot.y),
                        [spot.color, PALETTE["gold_bright"]],
                        count=22,
                        speed_range=(45, 150),
                    )
                    return

            # Kliknięcie w niebo wystrzeliwuje fajerwerk w wybrane miejsce!
            if event.pos[1] < HEIGHT - 90:
                self.audio.play_sfx("fw_launch", volume=0.6)
                self.particles.launch_firework(event.pos[0], max(80, min(event.pos[1], 320)))

    def _export_keepsake_png(
        self,
        _screen: pygame.Surface,
        fonts: FontManager,
        glow: GlowCache,
        backdrop_draw_fn,
    ) -> Path:
        """Renderuje czystą, bezprzyciskową pamiątkową kartkę PNG dla kontrahenta."""
        EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", self.cfg.get("recipient_company", "kontrahent")).strip("_").lower()
        out_path = EXPORTS_DIR / f"karta_swiateczna_{slug or 'b2b'}.png"

        keepsake = pygame.Surface((WIDTH, HEIGHT))
        backdrop_draw_fn(keepsake)
        # Dorysuj kartę w trybie bez paska przycisków i z pełnym tekstem życzeń
        prev_chars = self.type_chars
        self.type_chars = 9999.0
        self.draw(keepsake, fonts, glow, hide_controls=True)
        self.type_chars = prev_chars

        # Złota ramka pamiątkowa
        pygame.draw.rect(keepsake, PALETTE["gold"], pygame.Rect(14, 14, WIDTH - 28, HEIGHT - 28), width=2, border_radius=20)
        pygame.image.save(keepsake, str(out_path))
        return out_path

    def _export_mail_bundle(
        self,
        fonts: FontManager,
        glow: GlowCache,
        backdrop_draw_fn,
    ) -> Tuple[Path, Path, Path]:
        """Generuje index.html (GitHub Pages), animację GIF i szkic maila .eml."""
        prev_chars = self.type_chars
        self.type_chars = 9999.0

        def render_step(step_dt: float, target_surf: pygame.Surface) -> None:
            self.time += step_dt
            self.particles.update(step_dt)
            backdrop_draw_fn(target_surf)
            self.draw(target_surf, fonts, glow, hide_controls=True)
            self.particles.draw(target_surf, fonts.get("sans", 15, bold=True))

        res = export_email_package(self.cfg, render_step)
        self.type_chars = prev_chars
        return res

    def update(self, dt: float, mouse_pos: Tuple[int, int]) -> None:
        self.time += dt
        for btn in self.buttons:
            btn.update(dt, mouse_pos)

        self.hovered_ornament = -1
        for spot in self.ornaments:
            dx = mouse_pos[0] - spot.x
            dy = mouse_pos[1] - spot.y
            if dx * dx + dy * dy <= (spot.radius + 6) ** 2:
                self.hovered_ornament = spot.index
                break

        # Automatyczne delikatne fajerwerki w tle
        self.fw_timer -= dt
        if self.fw_timer <= 0.0:
            self.fw_timer = random.uniform(2.2, 3.6)
            self.particles.launch_firework(
                random.uniform(120, WIDTH - 120), random.uniform(95, 225)
            )
            self.audio.play_sfx("fw_launch", volume=0.35)

        # Animacja pisania życzeń (typewriter)
        full_len = len(self._full_greeting_text())
        if self.type_chars < full_len:
            self.type_chars = min(float(full_len), self.type_chars + dt * 42.0)
            cur_int = int(self.type_chars)
            if cur_int > self.last_tick_char and cur_int % 3 == 0:
                self.audio.play_sfx("tick", volume=0.25)
            self.last_tick_char = cur_int

        if self.toast_timer > 0.0:
            self.toast_timer = max(0.0, self.toast_timer - dt)

    def draw(
        self,
        surface: pygame.Surface,
        fonts: FontManager,
        glow: GlowCache,
        hide_controls: bool = False,
    ) -> None:
        # Lewa strona: Choinka Sukcesów w pełnym blasku
        self.ornaments = draw_christmas_tree(
            surface,
            glow,
            cx=275,
            base_y=HEIGHT - 142,
            scale=1.15,
            progress=1.0,
            time_s=self.time,
            hovered_ornament=self.hovered_ornament,
            selected_ornament=self.selected_milestone,
        )

        if not hide_controls:
            hint = fonts.get("sans", 13).render(
                "Kliknij bombki na choince lub dowolne miejsce na niebie!",
                True,
                PALETTE["gold_bright"],
            )
            surface.blit(hint, hint.get_rect(center=(275, HEIGHT - 78)))

        # Prawa strona: Karta Życzeń B2B
        card = pygame.Rect(525, 76, 632, HEIGHT - 156)
        draw_rounded_glass(
            surface,
            card,
            bg_color=PALETTE["glass_bg"],
            alpha=215,
            border_color=PALETTE["gold"],
            border_alpha=155,
            radius=22,
            border_width=2,
        )

        # Wstążka odbiorcy
        pill = pygame.Rect(card.x + 34, card.y + 26, card.width - 68, 34)
        draw_rounded_glass(
            surface, pill, bg_color=(26, 52, 96), alpha=220, border_color=PALETTE["gold_deep"], border_alpha=140, radius=10
        )
        rec_txt = fonts.get("sans", 14, bold=True).render(
            f"DLA: {self.cfg['recipient_name'].upper()}  ·  {self.cfg['recipient_company']}",
            True,
            PALETTE["gold_bright"],
        )
        surface.blit(rec_txt, rec_txt.get_rect(center=pill.center))

        # Tytuł życzeń (automatyczne dopasowanie rozmiaru do szerokości karty)
        title_str = self.cfg.get("greeting_title", "Wesołych Świąt!")
        max_title_w = card.width - 72
        title_size = 26
        title_font = fonts.get("serif", title_size, bold=True)
        while title_size > 17 and title_font.size(title_str)[0] > max_title_w:
            title_size -= 1
            title_font = fonts.get("serif", title_size, bold=True)
        title = title_font.render(title_str, True, PALETTE["frost"])
        surface.blit(title, (card.x + 36, card.y + 82))

        pygame.draw.line(
            surface,
            PALETTE["gold_deep"],
            (card.x + 36, card.y + 124),
            (card.right - 36, card.y + 124),
            1,
        )

        # Animowany tekst życzeń (linia po linii)
        full_text = self._full_greeting_text()
        shown_text = full_text[: int(self.type_chars)]
        lines = shown_text.split("\n")
        body_font = fonts.get("sans", 17)
        y_cursor = card.y + 144
        for line in lines:
            surf = body_font.render(line, True, PALETTE["frost"])
            surface.blit(surf, (card.x + 36, y_cursor))
            y_cursor += 30

        # Sekcja aktywnego kamienia milowego (z klikniętej bombki)
        milestones = self.cfg.get("milestones", [])
        if milestones:
            ms = milestones[self.selected_milestone % len(milestones)]
            ms_box = pygame.Rect(card.x + 34, card.y + 296, card.width - 68, 138)
            draw_rounded_glass(
                surface,
                ms_box,
                bg_color=(12, 26, 52),
                alpha=225,
                border_color=PALETTE["aurora_cyan"],
                border_alpha=145,
                radius=14,
            )
            badge = fonts.get("mono", 12, bold=True).render(ms.get("badge", ""), True, PALETTE["aurora_cyan"])
            ms_title = fonts.get("serif", 19, bold=True).render(ms.get("title", ""), True, PALETTE["gold_bright"])
            surface.blit(badge, (ms_box.x + 18, ms_box.y + 14))
            surface.blit(ms_title, (ms_box.x + 18, ms_box.y + 38))

            # Łamanie wierszy opisu kamienia milowego
            desc_font = fonts.get("sans", 14)
            words = ms.get("description", "").split()
            wrapped: List[str] = []
            cur = ""
            for w in words:
                test = f"{cur} {w}".strip()
                if desc_font.size(test)[0] <= ms_box.width - 36:
                    cur = test
                else:
                    wrapped.append(cur)
                    cur = w
            if cur:
                wrapped.append(cur)

            dy = ms_box.y + 72
            for wline in wrapped[:2]:
                surface.blit(desc_font.render(wline, True, PALETTE["muted"]), (ms_box.x + 18, dy))
                dy += 22

        # Podpis nadawcy
        sig = fonts.get("serif", 20, bold=True).render(
            f"— {self.cfg['sender_name']}", True, PALETTE["gold_bright"]
        )
        tag = fonts.get("sans", 13).render(self.cfg.get("sender_tagline", ""), True, PALETTE["muted"])
        surface.blit(sig, (card.x + 36, card.bottom - 76))
        surface.blit(tag, (card.x + 36, card.bottom - 46))

        if not hide_controls:
            for btn in self.buttons:
                btn.draw(surface, fonts)

            if self.toast_timer > 0.0:
                t_surf = fonts.get("sans", 14, bold=True).render(self.toast_text, True, PALETTE["frost"])
                tw = max(360, min(WIDTH - 48, t_surf.get_width() + 44))
                toast_rect = pygame.Rect(WIDTH // 2 - tw // 2, 20, tw, 38)
                draw_rounded_glass(
                    surface,
                    toast_rect,
                    bg_color=PALETTE["emerald_dark"],
                    alpha=235,
                    border_color=PALETTE["emerald"],
                    border_alpha=220,
                    radius=18,
                )
                surface.blit(t_surf, t_surf.get_rect(center=toast_rect.center))


# ---------------------------------------------------------------------------
# MODAL PERSONALIZACJI KONTRAHENTA
# ---------------------------------------------------------------------------

class PersonalizeOverlay:
    """Pozwala nadawcy edytować dane kontrahenta i zapisać config.json na żywo."""

    def __init__(self, cfg: Dict[str, Any], audio: AudioEngine) -> None:
        self.cfg = cfg
        self.audio = audio
        self.active = False

        box = pygame.Rect(WIDTH // 2 - 330, 86, 660, 590)
        self.box = box
        self.inputs = [
            TextInput(pygame.Rect(box.x + 36, box.y + 92, 588, 36), "Imię / zwrot do odbiorcy", cfg["recipient_name"]),
            TextInput(pygame.Rect(box.x + 36, box.y + 162, 588, 36), "Nazwa firmy kontrahenta", cfg["recipient_company"]),
            TextInput(pygame.Rect(box.x + 36, box.y + 232, 588, 36), "Nadawca (Twoje imię / nazwa firmy)", cfg["sender_name"]),
            TextInput(pygame.Rect(box.x + 36, box.y + 302, 588, 36), "Nagłówek życzeń", cfg["greeting_title"]),
            TextInput(
                pygame.Rect(box.x + 36, box.y + 372, 588, 36),
                "Życzenia — akapit 1",
                cfg["greeting_lines"][0] if cfg["greeting_lines"] else "",
                max_len=85,
            ),
            TextInput(
                pygame.Rect(box.x + 36, box.y + 442, 588, 36),
                "Życzenia — akapit 2",
                cfg["greeting_lines"][1] if len(cfg["greeting_lines"]) > 1 else "",
                max_len=85,
            ),
        ]

        self.btn_save = GlassButton(
            pygame.Rect(box.right - 220, box.bottom - 66, 184, 42),
            "Zapisz i zastosuj",
            accent=PALETTE["gold"],
            filled=True,
            font_size=15,
        )
        self.btn_cancel = GlassButton(
            pygame.Rect(box.x + 36, box.bottom - 66, 140, 42),
            "Anuluj",
            accent=PALETTE["crimson"],
            font_size=15,
        )

    def open(self) -> None:
        self.active = True
        self.inputs[0].text = self.cfg.get("recipient_name", "")
        self.inputs[1].text = self.cfg.get("recipient_company", "")
        self.inputs[2].text = self.cfg.get("sender_name", "")
        self.inputs[3].text = self.cfg.get("greeting_title", "")
        lines = self.cfg.get("greeting_lines", ["", ""])
        self.inputs[4].text = lines[0] if len(lines) > 0 else ""
        self.inputs[5].text = lines[1] if len(lines) > 1 else ""

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Zwraca True jeśli zapisano zmiany."""
        if not self.active:
            return False

        for inp in self.inputs:
            inp.handle_event(event)

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.active = False
            return False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.btn_cancel.hit_test(event.pos):
                self.audio.play_sfx("ui_click")
                self.active = False
                return False
            if self.btn_save.hit_test(event.pos):
                self.audio.play_sfx("ornament")
                self.cfg["recipient_name"] = self.inputs[0].text.strip() or "Szanowny Partnerze"
                self.cfg["recipient_company"] = self.inputs[1].text.strip() or "Firma Partnerska"
                self.cfg["sender_name"] = self.inputs[2].text.strip() or "Twój Zespół"
                self.cfg["greeting_title"] = self.inputs[3].text.strip() or "Wesołych Świąt!"
                lines = list(self.cfg.get("greeting_lines", []))
                while len(lines) < 2:
                    lines.append("")
                lines[0] = self.inputs[4].text.strip()
                lines[1] = self.inputs[5].text.strip()
                self.cfg["greeting_lines"] = lines
                save_config(self.cfg)
                sync_github_pages_index(self.cfg)
                self.active = False
                return True
        return False

    def update(self, dt: float, mouse_pos: Tuple[int, int]) -> None:
        if not self.active:
            return
        for inp in self.inputs:
            inp.update(dt)
        self.btn_save.update(dt, mouse_pos)
        self.btn_cancel.update(dt, mouse_pos)

    def draw(self, surface: pygame.Surface, fonts: FontManager) -> None:
        if not self.active:
            return
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((4, 8, 20, 185))
        surface.blit(dim, (0, 0))

        draw_rounded_glass(
            surface,
            self.box,
            bg_color=PALETTE["glass_bg"],
            alpha=245,
            border_color=PALETTE["gold"],
            border_alpha=185,
            radius=20,
            border_width=2,
        )

        title = fonts.get("serif", 24, bold=True).render(
            "Personalizacja Kartki dla Kontrahenta", True, PALETTE["gold_bright"]
        )
        surface.blit(title, (self.box.x + 36, self.box.y + 24))

        for inp in self.inputs:
            inp.draw(surface, fonts)

        self.btn_cancel.draw(surface, fonts)
        self.btn_save.draw(surface, fonts)
