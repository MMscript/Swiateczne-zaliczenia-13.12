"""Systemy cząsteczek, zorza polarna, paralaksa śniegu, fajerwerki i poświaty HDR."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np
import pygame

from config import HEIGHT, PALETTE, WIDTH, clamp, lerp_color


class GlowCache:
    """Buforuje miękkie tekstury poświaty (bloom) generowane przez NumPy."""

    def __init__(self) -> None:
        self._cache: Dict[Tuple[Tuple[int, int, int], int, int], pygame.Surface] = {}

    def get(
        self, color: Tuple[int, int, int], radius: int, max_alpha: int = 160
    ) -> pygame.Surface:
        key = (color, radius, max_alpha)
        if key in self._cache:
            return self._cache[key]

        size = radius * 2
        y, x = np.ogrid[-radius:radius, -radius:radius]
        dist = np.sqrt(x * x + y * y) / max(radius, 1)
        falloff = (np.clip(1.0 - dist, 0.0, 1.0) ** 2.4) * (max_alpha / 255.0)

        # BLEND_RGB_ADD dodaje wartości RGB bez mnożenia przez alpha, więc skalujemy RGB przez falloff
        surf = pygame.Surface((size, size))
        rgb = pygame.surfarray.pixels3d(surf)
        rgb[:, :, 0] = (color[0] * falloff).astype(np.uint8).T
        rgb[:, :, 1] = (color[1] * falloff).astype(np.uint8).T
        rgb[:, :, 2] = (color[2] * falloff).astype(np.uint8).T
        del rgb

        self._cache[key] = surf
        return surf

    def draw(
        self,
        surface: pygame.Surface,
        color: Tuple[int, int, int],
        pos: Tuple[float, float],
        radius: int,
        max_alpha: int = 160,
    ) -> None:
        glow = self.get(color, radius, max_alpha)
        surface.blit(
            glow,
            (int(pos[0] - radius), int(pos[1] - radius)),
            special_flags=pygame.BLEND_RGB_ADD,
        )


@dataclass
class Star:
    x: float
    y: float
    radius: float
    phase: float
    speed: float
    color: Tuple[int, int, int]


@dataclass
class Snowflake:
    x: float
    y: float
    layer: int  # 0 = daleko, 1 = środek, 2 = blisko
    speed_y: float
    size: float
    phase: float
    sway: float
    alpha: int


@dataclass
class Spark:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    size: float
    gravity: float = 180.0
    drag: float = 0.985
    twinkle: bool = False


@dataclass
class Rocket:
    x: float
    y: float
    vx: float
    vy: float
    target_y: float
    color: Tuple[int, int, int]
    trail_timer: float = 0.0


@dataclass
class FloatingText:
    x: float
    y: float
    text: str
    color: Tuple[int, int, int]
    life: float
    max_life: float
    scale: float = 1.0


class BackdropRenderer:
    """Tło nocne: gradient nieba, gwiazdy, dynamiczna zorza polarna i ośnieżone wzgórza."""

    def __init__(self, glow_cache: GlowCache) -> None:
        self.glow = glow_cache
        self.gradient_surf = self._build_gradient()
        self.hills_surf = self._build_hills()
        self.aurora_surf = pygame.Surface((WIDTH, int(HEIGHT * 0.56)), pygame.SRCALPHA)
        self.stars: List[Star] = []
        rng = random.Random(2026)
        for _ in range(95):
            self.stars.append(
                Star(
                    x=rng.uniform(10, WIDTH - 10),
                    y=rng.uniform(12, HEIGHT * 0.62),
                    radius=rng.choice([1.0, 1.3, 1.6, 2.2]),
                    phase=rng.uniform(0, math.tau),
                    speed=rng.uniform(1.1, 3.0),
                    color=rng.choice(
                        [PALETTE["frost"], PALETTE["gold_bright"], (190, 222, 255)]
                    ),
                )
            )
        self.time = 0.0

    def _build_gradient(self) -> pygame.Surface:
        surf = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            t = y / HEIGHT
            col = lerp_color(PALETTE["bg_top"], PALETTE["bg_bottom"], t ** 0.9)
            pygame.draw.line(surf, col, (0, y), (WIDTH, y))
        return surf

    def _build_hills(self) -> pygame.Surface:
        surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        # Dalekie pasmo
        pts_far = [(0, HEIGHT)]
        for x in range(0, WIDTH + 20, 20):
            y = HEIGHT - 125 - 28 * math.sin(x * 0.0055 + 0.4) - 14 * math.cos(x * 0.013)
            pts_far.append((x, int(y)))
        pts_far.append((WIDTH, HEIGHT))
        pygame.draw.polygon(surf, (15, 31, 62, 235), pts_far)

        # Bliższe ośnieżone wzgórze
        pts_near = [(0, HEIGHT)]
        for x in range(0, WIDTH + 20, 20):
            y = HEIGHT - 76 - 20 * math.sin(x * 0.007 - 1.1) - 8 * math.sin(x * 0.019)
            pts_near.append((x, int(y)))
        pts_near.append((WIDTH, HEIGHT))
        pygame.draw.polygon(surf, (23, 47, 86, 255), pts_near)

        # Delikatna śnieżna poświata na grzbiecie wzgórza
        rim_pts = pts_near[1:-1]
        if len(rim_pts) > 2:
            pygame.draw.lines(surf, (140, 182, 232, 95), False, rim_pts, 3)

        # Sylwetki odległych świerków na horyzoncie
        rng = random.Random(77)
        for _ in range(28):
            tx = rng.randint(20, WIDTH - 20)
            base_y = int(HEIGHT - 78 - 20 * math.sin(tx * 0.007 - 1.1))
            th = rng.randint(24, 52)
            tw = int(th * 0.48)
            tree_pts = [(tx, base_y - th), (tx - tw // 2, base_y + 4), (tx + tw // 2, base_y + 4)]
            pygame.draw.polygon(surf, (12, 27, 54, 210), tree_pts)
        return surf

    def update(self, dt: float) -> None:
        self.time += dt

    def draw(self, surface: pygame.Surface, aurora_intensity: float = 1.0) -> None:
        surface.blit(self.gradient_surf, (0, 0))

        # Zorza polarna (miękkie warstwowe wstęgi sinusoidalne)
        if aurora_intensity > 0.05:
            self.aurora_surf.fill((0, 0, 0, 0))
            step = 18
            for band in range(4):
                pts_top = []
                pts_bot = []
                phase = self.time * (0.35 + band * 0.1) + band * 1.7
                base_y = 78 + band * 38
                for x in range(0, WIDTH + step, step):
                    wave = math.sin(x * 0.0045 + phase) * 32 + math.cos(x * 0.01 - phase * 0.7) * 16
                    thickness = 85 + 32 * math.sin(x * 0.007 + phase * 1.2)
                    pts_top.append((x, int(base_y + wave)))
                    pts_bot.append((x, int(base_y + wave + thickness)))
                poly = pts_top + list(reversed(pts_bot))
                col = (
                    (46, 216, 178, int(18 * aurora_intensity))
                    if band % 2 == 0
                    else (122, 108, 228, int(15 * aurora_intensity))
                )
                pygame.draw.polygon(self.aurora_surf, col, poly)
            surface.blit(self.aurora_surf, (0, 0))

        # Migoczące gwiazdy
        for s in self.stars:
            twinkle = 0.55 + 0.45 * math.sin(self.time * s.speed + s.phase)
            r = max(1, int(s.radius * (0.85 + 0.3 * twinkle)))
            pygame.draw.circle(surface, s.color, (int(s.x), int(s.y)), r)
            if s.radius > 1.8 and twinkle > 0.8:
                self.glow.draw(surface, s.color, (s.x, s.y), 10, max_alpha=65)

        surface.blit(self.hills_surf, (0, 0))


class SnowSystem:
    """Trzywarstwowy śnieg z paralaksą i subtelną reakcją na wiatr kursora."""

    def __init__(self, count: int = 125) -> None:
        self.flakes: List[Snowflake] = []
        rng = random.Random(999)
        for _ in range(count):
            layer = rng.choices([0, 1, 2], weights=[0.45, 0.35, 0.20])[0]
            self.flakes.append(
                Snowflake(
                    x=rng.uniform(0, WIDTH),
                    y=rng.uniform(0, HEIGHT),
                    layer=layer,
                    speed_y=(24, 46, 78)[layer] * rng.uniform(0.85, 1.25),
                    size=(1.6, 2.8, 4.2)[layer],
                    phase=rng.uniform(0, math.tau),
                    sway=(12, 22, 35)[layer],
                    alpha=(95, 150, 215)[layer],
                )
            )
        self.time = 0.0

    def update(self, dt: float, mouse_x: float) -> None:
        self.time += dt
        wind = ((mouse_x / WIDTH) - 0.5) * 42.0
        for f in self.flakes:
            factor = (0.4, 0.85, 1.35)[f.layer]
            f.y += f.speed_y * dt
            f.x += (wind * factor + math.sin(self.time * 1.4 + f.phase) * f.sway) * dt
            if f.y > HEIGHT + 8:
                f.y = -8
                f.x = random.uniform(0, WIDTH)
            if f.x < -10:
                f.x = WIDTH + 10
            elif f.x > WIDTH + 10:
                f.x = -10

    def draw(self, surface: pygame.Surface) -> None:
        for f in self.flakes:
            col = (240, 246, 255)
            if f.layer == 2:
                # Większy płatek ma delikatną obwódkę alpha
                pygame.draw.circle(surface, col, (int(f.x), int(f.y)), int(f.size))
            else:
                pygame.draw.circle(
                    surface,
                    lerp_color(PALETTE["bg_bottom"], col, f.alpha / 255.0),
                    (int(f.x), int(f.y)),
                    max(1, int(f.size)),
                )


class ParticleSystem:
    """Iskry, eksplozje prezentów, fajerwerki wieloetapowe i komunikaty."""

    def __init__(self, glow_cache: GlowCache) -> None:
        self.glow = glow_cache
        self.sparks: List[Spark] = []
        self.rockets: List[Rocket] = []
        self.texts: List[FloatingText] = []

    def emit_burst(
        self,
        pos: Tuple[float, float],
        colors: List[Tuple[int, int, int]],
        count: int = 24,
        speed_range: Tuple[float, float] = (60.0, 220.0),
        gravity: float = 160.0,
        life_range: Tuple[float, float] = (0.45, 1.05),
        twinkle: bool = True,
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(*speed_range)
            life = random.uniform(*life_range)
            self.sparks.append(
                Spark(
                    x=pos[0],
                    y=pos[1],
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    life=life,
                    max_life=life,
                    color=random.choice(colors),
                    size=random.uniform(2.0, 4.4),
                    gravity=gravity,
                    twinkle=twinkle,
                )
            )

    def emit_trail(
        self, pos: Tuple[float, float], color: Tuple[int, int, int], count: int = 2
    ) -> None:
        for _ in range(count):
            self.sparks.append(
                Spark(
                    x=pos[0] + random.uniform(-6, 6),
                    y=pos[1] + random.uniform(-4, 4),
                    vx=random.uniform(-22, 22),
                    vy=random.uniform(10, 45),
                    life=0.38,
                    max_life=0.38,
                    color=color,
                    size=random.uniform(1.8, 3.2),
                    gravity=20.0,
                )
            )

    def launch_firework(
        self,
        start_x: float,
        target_y: float,
        color: Optional[Tuple[int, int, int]] = None,
    ) -> None:
        palette = [
            PALETTE["gold_bright"],
            PALETTE["emerald"],
            PALETTE["crimson"],
            PALETTE["aurora_cyan"],
            (255, 165, 220),
        ]
        chosen = color or random.choice(palette)
        self.rockets.append(
            Rocket(
                x=start_x,
                y=HEIGHT - 40,
                vx=random.uniform(-35, 35),
                vy=random.uniform(-590, -480),
                target_y=target_y,
                color=chosen,
            )
        )

    def add_floating_text(
        self,
        pos: Tuple[float, float],
        text: str,
        color: Tuple[int, int, int] = PALETTE["gold_bright"],
        duration: float = 1.15,
    ) -> None:
        self.texts.append(
            FloatingText(
                x=pos[0],
                y=pos[1],
                text=text,
                color=color,
                life=duration,
                max_life=duration,
            )
        )

    def update(
        self, dt: float, on_firework_burst: Optional[Callable[[], None]] = None
    ) -> None:
        # Rakiety fajerwerków
        alive_rockets: List[Rocket] = []
        for r in self.rockets:
            r.x += r.vx * dt
            r.y += r.vy * dt
            r.vy += 220.0 * dt
            r.trail_timer += dt
            if r.trail_timer >= 0.018:
                r.trail_timer = 0.0
                self.sparks.append(
                    Spark(
                        x=r.x,
                        y=r.y,
                        vx=random.uniform(-18, 18),
                        vy=random.uniform(30, 80),
                        life=0.32,
                        max_life=0.32,
                        color=PALETTE["gold_bright"],
                        size=2.4,
                        gravity=60.0,
                    )
                )
            if r.y <= r.target_y or r.vy >= -40:
                self.emit_burst(
                    (r.x, r.y),
                    [r.color, PALETTE["gold_bright"], PALETTE["frost"]],
                    count=46,
                    speed_range=(70.0, 265.0),
                    gravity=145.0,
                    life_range=(0.7, 1.4),
                )
                if on_firework_burst:
                    on_firework_burst()
            else:
                alive_rockets.append(r)
        self.rockets = alive_rockets

        # Iskry
        alive_sparks: List[Spark] = []
        for sp in self.sparks:
            sp.life -= dt
            if sp.life <= 0:
                continue
            sp.vx *= sp.drag ** (dt * 60.0)
            sp.vy = sp.vy * (sp.drag ** (dt * 60.0)) + sp.gravity * dt
            sp.x += sp.vx * dt
            sp.y += sp.vy * dt
            alive_sparks.append(sp)
        self.sparks = alive_sparks

        # Pływające napisy
        alive_texts: List[FloatingText] = []
        for ft in self.texts:
            ft.life -= dt
            if ft.life <= 0:
                continue
            ft.y -= 42.0 * dt
            alive_texts.append(ft)
        self.texts = alive_texts

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        for r in self.rockets:
            self.glow.draw(surface, r.color, (r.x, r.y), 14, max_alpha=180)
            pygame.draw.circle(surface, PALETTE["frost"], (int(r.x), int(r.y)), 3)

        for sp in self.sparks:
            ratio = clamp(sp.life / sp.max_life)
            if sp.twinkle and random.random() < 0.18:
                alpha_scale = 0.45
            else:
                alpha_scale = ratio
            rad = max(1, int(sp.size * (0.4 + 0.6 * ratio)))
            col = lerp_color(PALETTE["bg_top"], sp.color, alpha_scale)
            pygame.draw.circle(surface, col, (int(sp.x), int(sp.y)), rad)
            if sp.size >= 3.0 and ratio > 0.45:
                self.glow.draw(
                    surface,
                    sp.color,
                    (sp.x, sp.y),
                    10,
                    max_alpha=int(75 * alpha_scale),
                )

        for ft in self.texts:
            ratio = clamp(ft.life / ft.max_life)
            rendered = font.render(ft.text, True, ft.color)
            rendered.set_alpha(int(255 * (ratio ** 0.7)))
            rect = rendered.get_rect(center=(int(ft.x), int(ft.y)))
            surface.blit(rendered, rect)
