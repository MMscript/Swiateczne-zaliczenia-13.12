"""Główny punkt wejścia programu — Zimowa Symfonia Partnerstwa (Karta B2B)."""

from __future__ import annotations

import os
import sys

import pygame

from audio_engine import AudioEngine
from config import APP_TITLE, FPS, HEIGHT, WIDTH, FontManager, clamp, load_config
from particles import BackdropRenderer, GlowCache, ParticleSystem, SnowSystem
from scenes import EnvelopeScene, FinaleScene, MiniGameScene, PersonalizeOverlay
from ui_components import AudioWidget


def run_app(max_frames: int | None = None, start_scene: str = "envelope") -> None:
    """Uruchamia pętlę główną aplikacji multimedialnej."""
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    pygame.display.set_caption(APP_TITLE)
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    cfg = load_config()
    fonts = FontManager()
    glow = GlowCache()
    audio = AudioEngine()
    backdrop = BackdropRenderer(glow)
    snow = SnowSystem(count=130)
    particles = ParticleSystem(glow)
    audio_widget = AudioWidget((WIDTH - 220, 20))

    envelope_scene = EnvelopeScene(cfg, audio, particles)
    game_scene = MiniGameScene(cfg, audio, particles)
    finale_scene = FinaleScene(cfg, audio, particles)
    personalize = PersonalizeOverlay(cfg, audio)

    current = start_scene
    if current == "finale":
        finale_scene.reset()

    fade_alpha = 255.0
    fade_dir = -1  # -1 = rozjaśnienie, +1 = ściemnienie przed zmianą sceny
    next_scene: str | None = None

    def transition_to(target: str) -> None:
        nonlocal fade_dir, next_scene
        if next_scene is None:
            next_scene = target
            fade_dir = 1

    frame_count = 0
    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break

            if personalize.active:
                saved = personalize.handle_event(event)
                if saved and current == "finale":
                    finale_scene.type_chars = 0.0
                    finale_scene.last_tick_char = 0
                continue

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if audio_widget.hit_test(event.pos):
                    audio.start_ambient()
                    audio.toggle_mute()
                    continue

            if current == "envelope":
                envelope_scene.handle_event(event)
            elif current == "game":
                game_scene.handle_event(event)
            elif current == "finale":
                finale_scene.handle_event(
                    event,
                    screen,
                    fonts,
                    glow,
                    lambda surf: (backdrop.draw(surf), snow.draw(surf)),
                )

        # Aktualizacje globalne
        backdrop.update(dt)
        snow.update(dt, mouse_pos[0])
        audio.update(dt)
        audio_widget.update(mouse_pos)
        particles.update(
            dt,
            on_firework_burst=lambda: audio.play_sfx("fw_burst", volume=0.55),
        )

        if personalize.active:
            personalize.update(dt, mouse_pos)
        else:
            if current == "envelope":
                envelope_scene.update(dt, mouse_pos)
                if envelope_scene.request_personalize:
                    envelope_scene.request_personalize = False
                    personalize.open()
                if envelope_scene.done:
                    transition_to("game")
            elif current == "game":
                game_scene.update(dt, mouse_pos)
                if game_scene.done:
                    transition_to("finale")
            elif current == "finale":
                finale_scene.update(dt, mouse_pos)
                if finale_scene.request_personalize:
                    finale_scene.request_personalize = False
                    personalize.open()
                if finale_scene.request_replay:
                    finale_scene.request_replay = False
                    transition_to("game")

        # Obsługa płynnego przejścia (fade in/out)
        if fade_dir == 1:
            fade_alpha += dt * 520.0
            if fade_alpha >= 255.0:
                fade_alpha = 255.0
                if next_scene:
                    current = next_scene
                    next_scene = None
                    if current == "envelope":
                        envelope_scene.reset()
                    elif current == "game":
                        game_scene.reset()
                    elif current == "finale":
                        finale_scene.reset()
                fade_dir = -1
        elif fade_dir == -1 and fade_alpha > 0.0:
            fade_alpha = max(0.0, fade_alpha - dt * 440.0)

        # Rysowanie
        backdrop.draw(screen)
        snow.draw(screen)

        if current == "envelope":
            envelope_scene.draw(screen, fonts, glow)
        elif current == "game":
            game_scene.draw(screen, fonts, glow)
        elif current == "finale":
            finale_scene.draw(screen, fonts, glow)

        particles.draw(screen, fonts.get("sans", 15, bold=True))
        audio_widget.draw(
            screen, fonts, audio.get_spectrum(), audio.muted, audio.available
        )
        personalize.draw(screen, fonts)

        if fade_alpha > 1.0:
            fade_surf = pygame.Surface((WIDTH, HEIGHT))
            fade_surf.fill((6, 12, 26))
            fade_surf.set_alpha(int(clamp(fade_alpha / 255.0) * 255))
            screen.blit(fade_surf, (0, 0))

        pygame.display.flip()

        frame_count += 1
        if max_frames is not None and frame_count >= max_frames:
            running = False

    pygame.quit()


if __name__ == "__main__":
    start = "finale" if "--finale" in sys.argv else "envelope"
    if "--headless-test" in sys.argv:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
        run_app(max_frames=12, start_scene=start)
    else:
        run_app(start_scene=start)
