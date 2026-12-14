"""Desktop AR game entry point: menu navigation, recognition and rendering."""

import cv2
import math
import os
import time
from pathlib import Path
from mask_module import SukunaMask
from gesture_module import SukunaGesture
from voice_module import VoiceCommandListener
from motion_slash import MotionSlash
from ashura_module import AshuraArrow
from domain_timer import DomainTimer, activate_domain
from arrow_sprite import ArrowSprite
from display_panel import CharacterPanel
from mahoraga_game import MahoragaGame
from arcade_hazards import ArcadeHazards
from localization import tr, draw_label
from hit_effects import HitEffects
from decal_tracking import anchors
from game_mode import CLASSIC, FULL_BODY, game_mode_choice, scoring_sprite
from scenery import Arena, battle_backgrounds, compose_player
from hard_round import request_ashura, enforce_phase, resting_pose
from frame_pipeline import FrameVision
from game_config import CAMERA_BUFFER_SIZE, OPENCV_THREADS
from sound_effects import GameSounds, adaptation_state, check_adaptation, zone_sound
from menu_ui import MenuUI, MASK_BUTTONS
from calibration import ADJUSTMENTS, DEFAULT, adjust, body_in_frame, load_profiles, save_profiles
from menu_data import GUIDE, menu_text
from pause_state import GameClock, PauseBudget
from difficulty import ATTACK_INTERVALS
import motion_slash

BASE = Path(__file__).resolve().parent


VOICE_MODELS = {
    "ru": "vosk-model-small-ru-0.22",
    "en": "vosk-model-small-en-us-0.15",
    "ja": "vosk-model-small-ja-0.22",
}


def find_voice_model(lang="ru"):
    configured = os.getenv("VOSK_MODEL_PATH_" + lang.upper()) or (
        os.getenv("VOSK_MODEL_PATH") if lang == "ru" else None
    )
    name = VOICE_MODELS[lang]
    candidates = ([Path(configured)] if configured else []) + [
        BASE / "models" / name,
        BASE / name,
        BASE.parent / name,
    ]
    return next((p for p in candidates if (p / "am").is_dir()), None)


def main():
    print("Загрузка модулей / Loading modules...")
    if OPENCV_THREADS > 0:
        cv2.setNumThreads(OPENCV_THREADS)
    voice_app = None
    try:
        mask_app = SukunaMask(str(BASE / "sukuna_mask.png"))
        gesture_app = SukunaGesture()
        slash_app = MotionSlash()
        ashura_app = AshuraArrow(sprite=ArrowSprite(BASE / "Ashura-flame-loop-sparks.png"))
        character_panel = CharacterPanel(BASE / "mahoraga-animation.png")
    except Exception as e:
        print(f"Ошибка инициализации / Initialization error: {e}")
        return

    cap = cv2.VideoCapture(0)
    # Some camera backends ignore this hint; acquisition still works normally.
    cap.set(cv2.CAP_PROP_BUFFERSIZE, CAMERA_BUFFER_SIZE)
    language = None
    game_mode = None

    domain = DomainTimer()
    arena = Arena()
    game = MahoragaGame()
    audio = GameSounds()
    previous_adaptations = adaptation_state(game)
    clock = GameClock()
    pause_budget = PauseBudget()
    hazards = ArcadeHazards(clock.now())
    effects = HitEffects()
    window_name = "Sukuna AR & Gesture & Voice"
    cv2.namedWindow(window_name, cv2.WINDOW_AUTOSIZE)
    restart_requests = []
    menu_requests = []
    ui = MenuUI()
    screen = "language"
    guide_parent = "main"
    guide_page = 0
    last_canvas = None
    volume = 1.0
    running = True
    profile_path = BASE / "mask_profiles.json"
    profiles = load_profiles(profile_path)
    draft_mask = DEFAULT
    countdown_deadline = 0.0

    def select_language(lang):
        nonlocal language, voice_app, screen
        if voice_app is not None:
            voice_app.close()
            voice_app = None
        language = lang
        try:
            model_path = find_voice_model(lang)
            if model_path is not None:
                voice_app = VoiceCommandListener(model_path, lang=lang)
            else:
                print("Vosk model not found:", VOICE_MODELS[lang])
        except Exception as exc:
            print("Voice unavailable:", exc)
        screen = "main"

    def reset_round(adapted=False):
        """Reset transient effects, timers and scoring without losing allowed adaptation."""
        nonlocal previous_adaptations, last_canvas
        clock.resume()
        now = clock.now()
        if not game.restart(now, adapted=adapted):
            return False
        game.configure_difficulty(hazards.difficulty, now)
        previous_adaptations = adaptation_state(game)
        hazards.reset(now)
        effects.reset()
        pause_budget.reset()
        arena.reset(adapted=adapted)
        ashura_app.tick(max(now, ashura_app.deadline))
        slash_app.reset()
        slash_app.last_event.clear()
        restart_requests.clear()
        domain.deadline = 0.0
        gesture_app.blur_end_time = 0.0
        gesture_app.last_mask = None
        last_canvas = None
        if adapted:
            audio.play("adaptation")
        if voice_app:
            voice_app.consume_commands()
        return True

    def open_pause():
        nonlocal screen
        if pause_budget.open(clock.now()):
            clock.pause()
            screen = "paused"
            slash_app.reset()
            if audio.mixer is not None:
                audio.mixer.pause()
            return True
        return False

    def to_main():
        """Leave a round and restore the clean menu state."""
        nonlocal screen, game_mode, last_canvas
        clock.resume()
        if audio.mixer is not None:
            audio.mixer.stop()
            audio.mixer.unpause()
        screen = "main"
        game_mode = None
        character_panel.set_mode(None)
        last_canvas = None
        pause_budget.reset()
        arena.reset()
        restart_requests.clear()

    def menu_action(action):
        """All keyboard, speech and mouse menu actions share this state machine."""
        nonlocal screen, guide_parent, guide_page, game_mode, running, volume
        nonlocal draft_mask, countdown_deadline
        if not action:
            return
        if action == "exit":
            running = False
            return
        if screen == "language":
            if action in VOICE_MODELS:
                select_language(action)
        elif screen == "main":
            if action == "start":
                screen = "mode"
            elif action == "settings":
                screen = "settings"
            elif action == "guide":
                guide_parent = "main"
                guide_page = 0
                screen = "guide"
        elif screen == "mode":
            if action in (CLASSIC, FULL_BODY):
                game_mode = action
                character_panel.set_mode(game_mode)
                screen = "difficulty"
            elif action == "back":
                screen = "main"
        elif screen == "difficulty":
            if action in ATTACK_INTERVALS:
                hazards.difficulty = action
                guide_parent = "difficulty"
                guide_page = 0
                screen = "guide"
            elif action == "back":
                screen = "mode"
        elif screen == "settings":
            if action == "language":
                screen = "language"
            elif action == "back":
                screen = "main"
            elif action in ("volume_up", "volume_down"):
                volume = max(0.0, min(1.0, volume + (0.1 if action == "volume_up" else -0.1)))
                audio.set_master(volume)
            elif action in ("strict_up", "strict_down"):
                motion_slash.SLASH_STRICTNESS = max(
                    0.5,
                    min(
                        3.0,
                        motion_slash.SLASH_STRICTNESS + (0.1 if action == "strict_up" else -0.1),
                    ),
                )
        elif screen == "playing":
            if action == "pause":
                open_pause()
            elif action == "guide" and open_pause():
                guide_parent = "paused"
                guide_page = 0
                screen = "guide"
            elif action == "main":
                to_main()
        elif screen == "paused":
            if action in ("resume", "back"):
                clock.resume()
                screen = "playing"
                if audio.mixer is not None:
                    audio.mixer.unpause()
                if pause_budget.resume():
                    audio.play("adaptation")
            elif action == "main":
                to_main()
            elif action == "guide":
                guide_parent = "paused"
                guide_page = 0
                screen = "guide"
        elif screen == "guide":
            if action == "next" and guide_page < len(GUIDE[language]) - 1:
                guide_page += 1
            elif action == "close_guide":
                screen = guide_parent
            elif action == "back":
                if guide_page:
                    guide_page -= 1
                else:
                    screen = guide_parent
            elif action == "begin" and guide_parent in ("mode", "difficulty"):
                draft_mask = profiles.get(game_mode, DEFAULT)
                screen = "mask_setup"
            elif action == "main":
                to_main()
            elif action == "resume" and guide_parent == "paused":
                screen = "paused"
                menu_action("resume")
        elif screen == "mask_setup":
            if action in ADJUSTMENTS or action == "reset_mask":
                draft_mask = adjust(draft_mask, action)
            elif action == "back":
                screen = "guide"
            elif action in ("save_mask", "skip_mask"):
                if action == "save_mask":
                    profiles[game_mode] = draft_mask
                    try:
                        save_profiles(profile_path, profiles)
                    except OSError as exc:
                        print("Mask profile could not be saved to disk:", exc)
                countdown_deadline = time.monotonic() + 3.0
                screen = "countdown"
        elif screen == "countdown" and action == "back":
            screen = "mask_setup"

    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONUP:
            choice = ui.hit(x, y)
            if choice:
                menu_requests.append(choice)
                return
            choice = character_panel.button_at(x, y) if screen == "playing" else None
            if choice in ("adapted", "fresh") and game.state == "won":
                restart_requests.append(choice)

    cv2.setMouseCallback(window_name, on_mouse)

    while running and cap.isOpened():
        success, frame = cap.read()
        if not success:
            break

        frame = cv2.flip(frame, 1)
        commands = voice_app.consume_commands() if voice_app else []
        action_requests = menu_requests[:]
        menu_requests.clear()
        action_requests += [c for c in commands if c not in ("ashura", "domain")]
        for action in action_requests:
            before = screen
            menu_action(action)
            if screen != before or not running:
                break
        if not running:
            break
        if screen == "mask_setup":
            preview = mask_app.process(frame, mode=game_mode, calibration=draft_mask)
            panel_width = character_panel.panel_at_height(frame.shape[0]).shape[1]
            cv2.imshow(window_name, ui.mask_setup(panel_width, preview, language, draft_mask))
            key = cv2.waitKey(1) & 0xFF
            action = {
                13: "save_mask",
                10: "save_mask",
                ord("r"): "reset_mask",
                ord("s"): "skip_mask",
                27: "back",
                ord("q"): "exit",
            }.get(key)
            if ord("1") <= key <= ord("8"):
                action = MASK_BUTTONS[key - ord("1")]
            menu_action(action)
            continue
        if screen == "countdown":
            remaining = countdown_deadline - time.monotonic()
            if remaining <= 0 and reset_round():
                screen = "playing"
                continue
            # Warm the same pose tracker on clean frames before drawing the guide.
            full_body = game_mode == FULL_BODY
            ready = full_body and body_in_frame(ashura_app.process_pose(frame))
            preview = ui.framing_preview(
                frame, language, max(1, math.ceil(remaining)), ready, full_body
            )
            cv2.imshow(window_name, character_panel.compose(preview))
            key = cv2.waitKey(1) & 0xFF
            menu_action({27: "back", ord("q"): "exit"}.get(key))
            continue
        if screen != "playing":
            frozen = screen == "paused" or (screen == "guide" and guide_parent == "paused")
            canvas = (
                last_canvas
                if frozen and last_canvas is not None
                else character_panel.compose(frame)
            )
            cv2.imshow(
                window_name,
                ui.render(
                    canvas,
                    screen,
                    language or "ru",
                    guide_page,
                    guide_parent,
                    volume,
                    motion_slash.SLASH_STRICTNESS,
                ),
            )
            key = cv2.waitKey(1) & 0xFF
            options = list(ui.buttons)
            if key == ord("q"):
                menu_action("exit")
            elif key == 27 or key == ord("p") and screen == "paused":
                menu_action({"paused": "resume", "guide": "close_guide"}.get(screen, "back"))
            elif screen == "guide" and key in (13, 32):
                menu_action(
                    "next"
                    if guide_page < len(GUIDE[language]) - 1
                    else ("begin" if guide_parent in ("mode", "difficulty") else "back")
                )
            elif ord("1") <= key <= ord("9") and key - ord("1") < len(options):
                menu_action(options[key - ord("1")])
            continue
        # The shared RGB buffer is never modified by rendering.
        raw_frame = frame
        vision = FrameVision(raw_frame, gesture_app.segmentor)
        now = clock.now()
        game.tick(now)
        previous_adaptations = check_adaptation(game, previous_adaptations, audio.play)
        hand_results = gesture_app.hands.process(vision.rgb)
        pose_result = ashura_app.process_pose(raw_frame, rgb_frame=vision.rgb)
        # Resolve sign/confirmed domain first, including simultaneous voice events.
        arena.finish_domain(domain.active(now))
        sign_active = gesture_app.check_sign(
            hand_results, frame.shape[1], frame.shape[0], mode=game_mode, pose_result=pose_result
        )
        if sign_active:
            gesture_app.blur_end_time = now + gesture_app.BLUR_DURATION
        is_blur_active = now < gesture_app.blur_end_time
        if "domain" in commands:
            if activate_domain(domain, game, hazards, now, is_blur_active):
                arena.begin_domain()
                gesture_app.blur_end_time = max(gesture_app.blur_end_time, domain.deadline)
                previous_adaptations = check_adaptation(game, previous_adaptations, audio.play)
                print(tr(language, "domain_on"))
            else:
                print(tr(language, "sign_first"))
        if "ashura" in commands:
            request_ashura(game, hazards, ashura_app, now)
        enforce_phase(game, hazards, ashura_app, now)
        old_ashura_state = ashura_app.state
        ashura_app.update(raw_frame, hand_results, now, pose_result=pose_result, mode=FULL_BODY)
        if (
            old_ashura_state != "ready"
            and ashura_app.state == "ready"
            and ashura_app.sprite_points is not None
        ):
            audio.play("arrow")
        if old_ashura_state != "shot" and ashura_app.state == "shot":
            audio.play("explosion")
            arena.record_ashura()
            game.ashura(ashura_app.boosted, now, ashura_app.deadline)
            previous_adaptations = check_adaptation(game, previous_adaptations, audio.play)
        if ashura_app.state == "idle" and not sign_active:
            slash_app.update(raw_frame, pose_result, now, mode=game_mode)
            for slash_kind, stamp in slash_app.consume_events():
                audio.play("player_slash")
                hazards.record_slash(stamp)
                game.tick(stamp)
                if game.state == "playing" and hazards.counter_for_slash(
                    slash_kind, stamp, game.slash_immune
                ):
                    audio.play("mahoraga_line")
                    if hazards.hp == 0:
                        game.lose_hp()
                if game.slash(slash_kind, stamp):
                    effects.mahoraga_hit(
                        slash_kind,
                        stamp,
                        character_panel.alpha_at_height(
                            frame.shape[0], hazards.frame_index(now), resting_pose(game, now)
                        ),
                    )
                previous_adaptations = check_adaptation(game, previous_adaptations, audio.play)
        else:
            slash_app.reset()

        # During an opaque white flash, the expensive face paint and camera
        # segmentation are invisible. Gestures/voice remain active.
        white_flash = ashura_app.state == "shot" and now < ashura_app.deadline
        if not white_flash:
            frame = mask_app.process(
                frame,
                mode=game_mode,
                calibration=profiles.get(game_mode, DEFAULT),
                rgb_frame=vision.rgb,
            )
            ashura_app.apply_lighting(frame, now)
        else:
            mask_app.last_sprite_alpha = None

        # The old shrine/black background is temporary. Commit city damage only after it ends.
        domain_visible = domain.active(clock.now())
        h, w = raw_frame.shape[:2]
        left_width = character_panel.panel_at_height(h).shape[1]
        palms_boost = (
            ashura_app.state == "armed" and ashura_app.boosted and bool(ashura_app.fire_hands)
        )
        left_bg, player_bg = battle_backgrounds(
            arena,
            game_mode,
            h,
            left_width,
            w,
            domain_visible,
            is_blur_active,
            ashura_app.state,
            palms_boost,
        )
        camera_mask = vision.camera_mask
        if not white_flash:
            frame = compose_player(
                frame, camera_mask(), player_bg, pose_result, domain_visible, game_mode
            )
        else:
            frame = raw_frame.copy()
        if not white_flash and not is_blur_active and not domain_visible:
            draw_label(
                frame,
                tr(language, "sign_full" if game_mode == FULL_BODY else "sign"),
                y=0.055,
                color=(255, 255, 255),
                left=True,
                size_ratio=0.036,
            )

        if ashura_app.state == "idle":
            slash_app.draw(frame, now=clock.now(), lang=language)
        else:
            ashura_app.draw(frame, now=now, lang=language)
        render_now = clock.now()
        axes = anchors(pose_result, raw_frame.shape)
        enforce_phase(game, hazards, ashura_app, render_now)
        hazards.update(
            render_now,
            playing=game.state == "playing",
            visible=not white_flash,
            mask_provider=camera_mask,
            sample_time=now,
            sprite_alpha=scoring_sprite(game_mode, mask_app.last_sprite_alpha),
            on_hit=lambda zone, mask, stamp: effects.player_hit(zone, mask, stamp, axes),
            on_resolve=lambda zone: zone_sound(zone, audio.play),
        )
        if hazards.hp == 0:
            game.lose_hp()
        if not white_flash:
            if effects.player or effects.player_lines:
                effects.draw_player(frame, camera_mask(), axes)
            hazards.draw(frame, render_now, lang=language)
        if render_now < pause_budget.notice_until:
            draw_label(frame, menu_text(language, "adapted_pause"), y=0.72, color=(70, 170, 255))
        last_canvas = ui.pause_button(
            character_panel.compose(
                frame,
                game,
                render_now,
                frame_index=hazards.frame_index(render_now),
                lang=language,
                effects=effects,
                background=left_bg,
                resting=resting_pose(game, render_now),
            ),
            language,
        )
        cv2.imshow(window_name, last_canvas)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key in (27, ord("p")):
            menu_action("pause")
            continue
        if key == ord("a"):
            request_ashura(game, hazards, ashura_app, clock.now())
        if key == ord("d") and activate_domain(domain, game, hazards, clock.now(), is_blur_active):
            arena.begin_domain()
            gesture_app.blur_end_time = max(gesture_app.blur_end_time, domain.deadline)
            previous_adaptations = check_adaptation(game, previous_adaptations, audio.play)
        restart_mode = (
            "fresh" if key == ord("r") else (restart_requests[0] if restart_requests else None)
        )
        restart_requests.clear()
        if restart_mode is not None:
            reset_round(adapted=restart_mode == "adapted")

    if voice_app:
        voice_app.close()
    audio.close()
    ashura_app.close()
    gesture_app.hands.close()
    gesture_app.segmentor.close()
    mask_app.face_mesh.close()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
