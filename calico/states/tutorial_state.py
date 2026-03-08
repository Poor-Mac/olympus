"""Interactive tutorial — teaches mechanics step-by-step in controlled scenarios."""

import pygame
import math
from enum import Enum, auto
from calico.states.base_state import BaseState
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    PITCH_X, PITCH_Y, PITCH_WIDTH, PITCH_HEIGHT,
    PITCH_CENTER_X, PITCH_CENTER_Y,
    GOAL_RIGHT_RECT,
    COLOR_PARCHMENT_DARK, COLOR_DARK_WOOD, COLOR_DARK_WOOD_LIGHT,
    COLOR_GOLD_ACCENT,
)
from calico.entities.team import Team
from calico.entities.ball import Ball
from calico.entities.player import Position, PlayerState
from calico.systems.physics import PhysicsSystem
from calico.systems.combat import CombatSystem
from calico.systems.input_handler import InputHandler
from calico.systems.scoring import ScoringSystem
from calico.rendering.renderer import Renderer
from calico.rendering.pitch import draw_pitch
from calico.rendering.sprites import draw_players, draw_ball


# ---------------------------------------------------------------------------
# Phase definitions
# ---------------------------------------------------------------------------

class TutorialPhase(Enum):
    MOVEMENT = auto()
    SPRINT = auto()
    BALL_PICKUP = auto()
    PASSING = auto()
    SHOOTING = auto()
    PUNCHING = auto()
    TACKLING = auto()
    SWITCHING = auto()
    SCORING = auto()


PHASE_CONFIGS = [
    {
        "phase": TutorialPhase.MOVEMENT,
        "title": "I. Movement",
        "instruction": "Use W A S D to move your player around the pitch.",
        "key_hint": "W: Up    A: Left    S: Down    D: Right",
        "completion_text": "Well done! You can move freely.",
    },
    {
        "phase": TutorialPhase.SPRINT,
        "title": "II. Sprint",
        "instruction": "Hold SHIFT while moving to sprint. Watch your stamina bar!",
        "key_hint": "SHIFT + WASD: Sprint",
        "completion_text": "You feel the speed of a corridore!",
    },
    {
        "phase": TutorialPhase.BALL_PICKUP,
        "title": "III. Ball Pickup",
        "instruction": "Walk into the ball to pick it up automatically.",
        "key_hint": "Move toward the ball with WASD",
        "completion_text": "The ball is yours!",
    },
    {
        "phase": TutorialPhase.PASSING,
        "title": "IV. Passing",
        "instruction": "Face a teammate and press J to pass to them.",
        "key_hint": "J: Pass to nearest teammate ahead",
        "completion_text": "A fine pass worthy of a Florentine!",
    },
    {
        "phase": TutorialPhase.SHOOTING,
        "title": "V. Shooting",
        "instruction": "Press K to shoot toward the opponent's goal.",
        "key_hint": "K: Shoot toward goal",
        "completion_text": "A powerful shot!",
    },
    {
        "phase": TutorialPhase.PUNCHING,
        "title": "VI. Punching",
        "instruction": "Face the opponent and press L to punch and stun them.",
        "key_hint": "L: Punch (face your target)",
        "completion_text": "That is the spirit of Calcio Storico!",
    },
    {
        "phase": TutorialPhase.TACKLING,
        "title": "VII. Tackling",
        "instruction": "Press ; to tackle — lunges forward and knocks the ball loose!",
        "key_hint": ";: Tackle (longer range, knocks ball free)",
        "completion_text": "A devastating tackle!",
    },
    {
        "phase": TutorialPhase.SWITCHING,
        "title": "VIII. Player Switching",
        "instruction": "Press SPACE to switch control to the teammate nearest the ball.",
        "key_hint": "SPACE: Switch player",
        "completion_text": "Command your squadra!",
    },
    {
        "phase": TutorialPhase.SCORING,
        "title": "IX. Score a Caccia!",
        "instruction": "Put it all together — pick up the ball and score a goal!",
        "key_hint": "Move, pass, shoot -- score a caccia!",
        "completion_text": "CACCIA! You are ready for battle!",
    },
]


# ---------------------------------------------------------------------------
# Tutorial state
# ---------------------------------------------------------------------------

class TutorialState(BaseState):
    """Step-by-step interactive tutorial using real game systems."""

    def __init__(self, game):
        super().__init__(game)
        # Game systems
        self.team_a = None
        self.team_b = None
        self.ball = None
        self.physics = None
        self.combat = None
        self.input_handler = None
        self.renderer = None
        self.scoring = None

        # Tutorial state
        self.current_phase_index = 0
        self.phase_state = "intro"       # "intro" | "active" | "complete"
        self.controlled_player = None
        self.player_team = None
        self.opponent_team = None

        # Completion tracking
        self.tracker = {}
        self.phase_complete_timer = 0.0
        self.prev_pos = None             # for distance tracking

        # Visual cues
        self.target_pos = None           # pulsing gold circle

        # Fonts
        self.font_title = None
        self.font_instr = None
        self.font_hint = None
        self.font_complete = None
        self._fonts_ready = False

    # ------------------------------------------------------------------
    # State lifecycle
    # ------------------------------------------------------------------

    def enter(self, **kwargs):
        self.physics = PhysicsSystem()
        self.combat = CombatSystem()
        self.input_handler = InputHandler()
        self.renderer = Renderer()
        self.scoring = ScoringSystem()
        self._init_fonts()
        self._setup_phase(0)

    def exit(self):
        pass

    # ------------------------------------------------------------------
    # Fonts
    # ------------------------------------------------------------------

    def _init_fonts(self):
        if self._fonts_ready:
            return
        self.font_title = pygame.font.Font(None, 36)
        self.font_instr = pygame.font.Font(None, 28)
        self.font_hint = pygame.font.Font(None, 24)
        self.font_complete = pygame.font.Font(None, 40)
        self._fonts_ready = True

    # ------------------------------------------------------------------
    # Phase setup
    # ------------------------------------------------------------------

    def _setup_phase(self, index):
        self.current_phase_index = index
        self.phase_state = "intro"
        self.phase_complete_timer = 0.0
        self.tracker = {}
        self.target_pos = None
        self.prev_pos = None

        phase = PHASE_CONFIGS[index]["phase"]
        if phase in (TutorialPhase.MOVEMENT, TutorialPhase.SPRINT):
            self._setup_player_only()
        elif phase == TutorialPhase.BALL_PICKUP:
            self._setup_player_and_ball()
        elif phase == TutorialPhase.PASSING:
            self._setup_player_ball_teammates()
        elif phase == TutorialPhase.SHOOTING:
            self._setup_player_ball_goal()
        elif phase == TutorialPhase.PUNCHING:
            self._setup_player_and_dummy()
        elif phase == TutorialPhase.TACKLING:
            self._setup_player_and_dummy_with_ball()
        elif phase == TutorialPhase.SWITCHING:
            self._setup_full_team_loose_ball()
        elif phase == TutorialPhase.SCORING:
            self._setup_mini_match()

    # --- individual setups ---

    def _hide_all_except(self, team, keep):
        """Move all players not in *keep* off-screen."""
        for p in team.players:
            if p not in keep:
                p.pos = pygame.math.Vector2(-200, -200)
                p.home_pos = pygame.math.Vector2(-200, -200)
                p.is_human_controlled = False

    def _pick_controlled(self, team):
        """Pick a corridore (forward) as the controlled player."""
        fws = team.get_players_by_position(Position.CORRIDORE)
        cp = fws[0] if fws else team.players[0]
        cp.is_human_controlled = True
        return cp

    def _setup_player_only(self):
        self.team_a = Team("azzurri", attacking_right=True)
        self.team_b = None
        self.opponent_team = None
        self.player_team = self.team_a
        self.ball = None  # no ball on field

        self.controlled_player = self._pick_controlled(self.team_a)
        self.controlled_player.pos = pygame.math.Vector2(PITCH_CENTER_X, PITCH_CENTER_Y)
        self.controlled_player.home_pos = pygame.math.Vector2(PITCH_CENTER_X, PITCH_CENTER_Y)
        self._hide_all_except(self.team_a, {self.controlled_player})

    def _setup_player_and_ball(self):
        self._setup_player_only()
        bx = self.controlled_player.pos.x + 150
        by = self.controlled_player.pos.y
        self.ball = Ball(x=bx, y=by)
        self.target_pos = pygame.math.Vector2(bx, by)

    def _setup_player_ball_teammates(self):
        self.team_a = Team("azzurri", attacking_right=True)
        self.team_b = None
        self.opponent_team = None
        self.player_team = self.team_a

        fws = self.team_a.get_players_by_position(Position.CORRIDORE)
        self.controlled_player = fws[0]
        self.controlled_player.is_human_controlled = True
        self.controlled_player.pos = pygame.math.Vector2(PITCH_CENTER_X - 200, PITCH_CENTER_Y)
        self.controlled_player.home_pos = pygame.math.Vector2(self.controlled_player.pos)
        self.controlled_player.facing = pygame.math.Vector2(1, 0)

        tm1 = fws[1]
        tm1.pos = pygame.math.Vector2(PITCH_CENTER_X + 50, PITCH_CENTER_Y - 100)
        tm1.home_pos = pygame.math.Vector2(tm1.pos)

        tm2 = fws[2]
        tm2.pos = pygame.math.Vector2(PITCH_CENTER_X + 50, PITCH_CENTER_Y + 100)
        tm2.home_pos = pygame.math.Vector2(tm2.pos)

        self._hide_all_except(self.team_a, {self.controlled_player, tm1, tm2})

        self.ball = Ball()
        self.ball.attach_to(self.controlled_player)
        self.tracker["pass_started"] = False

    def _setup_player_ball_goal(self):
        self.team_a = Team("azzurri", attacking_right=True)
        self.team_b = None
        self.opponent_team = None
        self.player_team = self.team_a

        self.controlled_player = self._pick_controlled(self.team_a)
        self.controlled_player.pos = pygame.math.Vector2(
            GOAL_RIGHT_RECT.left - 250, PITCH_CENTER_Y
        )
        self.controlled_player.home_pos = pygame.math.Vector2(self.controlled_player.pos)
        self.controlled_player.facing = pygame.math.Vector2(1, 0)
        self._hide_all_except(self.team_a, {self.controlled_player})

        self.ball = Ball()
        self.ball.attach_to(self.controlled_player)
        self.target_pos = pygame.math.Vector2(GOAL_RIGHT_RECT.centerx, GOAL_RIGHT_RECT.centery)

    def _setup_player_and_dummy(self):
        self.team_a = Team("azzurri", attacking_right=True)
        self.team_b = Team("rossi", attacking_right=False)
        self.opponent_team = self.team_b
        self.player_team = self.team_a
        self.ball = None

        self.controlled_player = self._pick_controlled(self.team_a)
        self.controlled_player.pos = pygame.math.Vector2(PITCH_CENTER_X - 60, PITCH_CENTER_Y)
        self.controlled_player.home_pos = pygame.math.Vector2(self.controlled_player.pos)
        self.controlled_player.facing = pygame.math.Vector2(1, 0)
        self._hide_all_except(self.team_a, {self.controlled_player})

        dummy = self.team_b.players[0]
        dummy.pos = pygame.math.Vector2(PITCH_CENTER_X + 30, PITCH_CENTER_Y)
        dummy.home_pos = pygame.math.Vector2(dummy.pos)
        self._hide_all_except(self.team_b, {dummy})
        self.target_pos = pygame.math.Vector2(dummy.pos)

    def _setup_player_and_dummy_with_ball(self):
        self.team_a = Team("azzurri", attacking_right=True)
        self.team_b = Team("rossi", attacking_right=False)
        self.opponent_team = self.team_b
        self.player_team = self.team_a

        self.controlled_player = self._pick_controlled(self.team_a)
        self.controlled_player.pos = pygame.math.Vector2(PITCH_CENTER_X - 80, PITCH_CENTER_Y)
        self.controlled_player.home_pos = pygame.math.Vector2(self.controlled_player.pos)
        self.controlled_player.facing = pygame.math.Vector2(1, 0)
        self._hide_all_except(self.team_a, {self.controlled_player})

        dummy = self.team_b.players[0]
        dummy.pos = pygame.math.Vector2(PITCH_CENTER_X + 30, PITCH_CENTER_Y)
        dummy.home_pos = pygame.math.Vector2(dummy.pos)
        dummy.facing = pygame.math.Vector2(-1, 0)
        self._hide_all_except(self.team_b, {dummy})

        self.ball = Ball()
        self.ball.attach_to(dummy)
        self.target_pos = pygame.math.Vector2(dummy.pos)

    def _setup_full_team_loose_ball(self):
        self.team_a = Team("azzurri", attacking_right=True)
        self.team_b = None
        self.opponent_team = None
        self.player_team = self.team_a

        # Controlled player is the GK (far from ball)
        gk = self.team_a.get_players_by_position(Position.DATORE_INDIETRO)[0]
        gk.is_human_controlled = True
        self.controlled_player = gk

        # Ball near one of the forwards
        fws = self.team_a.get_players_by_position(Position.CORRIDORE)
        ball_near = fws[1]
        self.ball = Ball(x=ball_near.pos.x + 20, y=ball_near.pos.y)
        self.target_pos = pygame.math.Vector2(self.ball.pos)
        self.tracker["original_player"] = self.controlled_player

    def _setup_mini_match(self):
        self.team_a = Team("azzurri", attacking_right=True)
        self.team_b = Team("rossi", attacking_right=False)
        self.opponent_team = self.team_b
        self.player_team = self.team_a

        self.controlled_player = self._pick_controlled(self.team_a)

        # Keep only 3 opponents (2 enforcers + GK) to make scoring easier
        gk = self.team_b.get_players_by_position(Position.DATORE_INDIETRO)[0]
        enfs = self.team_b.get_players_by_position(Position.SCONCIATORE)
        keep_b = {gk}
        for e in enfs:
            keep_b.add(e)
        self._hide_all_except(self.team_b, keep_b)

        self.ball = Ball()
        self.target_pos = pygame.math.Vector2(GOAL_RIGHT_RECT.centerx, GOAL_RIGHT_RECT.centery)

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------

    def update(self, dt):
        config = PHASE_CONFIGS[self.current_phase_index]

        if self.phase_state == "intro":
            # Player can still see the setup; wait for input or a brief moment
            return

        if self.phase_state == "complete":
            self.phase_complete_timer += dt
            self._update_game_systems(dt)
            if self.phase_complete_timer >= 2.0:
                self._advance_phase()
            return

        # Active phase
        self._update_game_systems(dt)
        self._update_completion_tracking(dt)
        if self._check_completion():
            self.phase_state = "complete"
            self.phase_complete_timer = 0.0

    def _update_game_systems(self, dt):
        """Run physics and effects on the tutorial entities."""
        if self.controlled_player is None:
            return

        keys = pygame.key.get_pressed()
        teammates = self.player_team.players if self.player_team else []
        opponents = self.opponent_team.players if self.opponent_team else []

        self.input_handler.process(
            self.controlled_player, keys, self.ball,
            teammates, opponents, self.player_team,
        )

        # Collect visible players
        all_players = []
        if self.team_a:
            all_players += [p for p in self.team_a.players if p.pos.x > -100]
        if self.team_b:
            all_players += [p for p in self.team_b.players if p.pos.x > -100]

        if self.ball is not None:
            self.physics.update(all_players, self.ball, dt)
        else:
            # Update player positions without ball
            for p in all_players:
                p.update(dt)
                self.physics._clamp_player_to_pitch(p)

        # Combat effects
        if self.combat.hit_events:
            self.renderer.process_combat_events(self.combat.hit_events)
            for evt in self.combat.hit_events:
                if evt["type"] == "punch":
                    self.tracker["punch_landed"] = True
                elif evt["type"] == "tackle":
                    self.tracker["tackle_landed"] = True
            self.combat.clear_events()

        # Renderer effects
        self.renderer.update_effects(dt, self.controlled_player, self.ball)

        # Scoring (only final phase)
        phase = PHASE_CONFIGS[self.current_phase_index]["phase"]
        if phase == TutorialPhase.SCORING and self.team_a and self.team_b and self.ball:
            score_event = self.scoring.check_score(self.ball, self.team_a, self.team_b)
            if score_event is not None:
                if score_event["type"] == "caccia":
                    if score_event["scoring_team"] == self.player_team:
                        self.tracker["scored"] = True
                        self.renderer.trigger_goal_celebration(score_event)
                    else:
                        self.ball.reset_to_center()
                elif score_event["type"] == "missed":
                    self.ball.reset_to_center()

    def _update_completion_tracking(self, dt):
        """Accumulate phase-specific metrics each frame."""
        phase = PHASE_CONFIGS[self.current_phase_index]["phase"]

        if phase == TutorialPhase.MOVEMENT:
            if self.prev_pos is not None:
                dist = self.controlled_player.pos.distance_to(self.prev_pos)
                self.tracker["distance"] = self.tracker.get("distance", 0) + dist
            self.prev_pos = pygame.math.Vector2(self.controlled_player.pos)

        elif phase == TutorialPhase.SPRINT:
            if self.controlled_player.state == PlayerState.SPRINTING:
                self.tracker["sprint_time"] = self.tracker.get("sprint_time", 0) + dt

        elif phase == TutorialPhase.PASSING:
            if self.ball is not None:
                if self.ball.carrier is None and self.controlled_player.has_ball is False:
                    self.tracker["pass_started"] = True
                if self.tracker.get("pass_started") and self.ball.carrier is not None:
                    if self.ball.carrier != self.controlled_player:
                        self.tracker["pass_received"] = True

        elif phase == TutorialPhase.SHOOTING:
            if self.ball is not None and self.ball.is_shot:
                self.tracker["shot_taken"] = True

    def _check_completion(self):
        phase = PHASE_CONFIGS[self.current_phase_index]["phase"]

        if phase == TutorialPhase.MOVEMENT:
            return self.tracker.get("distance", 0) >= 300

        elif phase == TutorialPhase.SPRINT:
            return self.tracker.get("sprint_time", 0) >= 1.5

        elif phase == TutorialPhase.BALL_PICKUP:
            return self.controlled_player.has_ball

        elif phase == TutorialPhase.PASSING:
            return self.tracker.get("pass_received", False)

        elif phase == TutorialPhase.SHOOTING:
            return self.tracker.get("shot_taken", False)

        elif phase == TutorialPhase.PUNCHING:
            return self.tracker.get("punch_landed", False)

        elif phase == TutorialPhase.TACKLING:
            return self.tracker.get("tackle_landed", False)

        elif phase == TutorialPhase.SWITCHING:
            return self.tracker.get("switched", False)

        elif phase == TutorialPhase.SCORING:
            return self.tracker.get("scored", False)

        return False

    def _advance_phase(self):
        next_idx = self.current_phase_index + 1
        if next_idx >= len(PHASE_CONFIGS):
            self.game.change_state("menu")
            return
        self._setup_phase(next_idx)

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.game.change_state("menu")
                return
            if event.key == pygame.K_RETURN:
                if self.phase_state == "intro":
                    self.phase_state = "active"
                    return
                if self.phase_state == "complete":
                    self._advance_phase()
                    return

        if self.phase_state != "active":
            return

        # Route game actions
        self._handle_game_action(event)

    def _handle_game_action(self, event):
        teammates = self.player_team.players if self.player_team else []
        opponents = self.opponent_team.players if self.opponent_team else []
        ball = self.ball if self.ball is not None else Ball(x=-200, y=-200)

        result = self.input_handler.handle_action_event(
            event, self.controlled_player, ball,
            teammates, opponents,
            self.player_team, self.combat,
        )

        if result == "switch":
            old = self.controlled_player
            new_player = self.input_handler.find_switch_target(
                self.controlled_player, teammates, ball,
            )
            if new_player is not None and new_player.pos.x > -100:
                self.controlled_player.is_human_controlled = False
                self.controlled_player = new_player
                self.controlled_player.is_human_controlled = True
                if self.controlled_player != old:
                    self.tracker["switched"] = True

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def draw(self, screen):
        config = PHASE_CONFIGS[self.current_phase_index]

        # Draw game world
        if self.team_b is not None:
            # Two teams — use full renderer
            self.renderer.draw_match(
                screen, self.team_a, self.team_b,
                self.ball if self.ball else Ball(x=-200, y=-200),
                0, self.controlled_player,
            )
        else:
            self._draw_tutorial_match(screen)

        # Visual cues
        self._draw_visual_cues(screen)

        # Instruction panel
        self._draw_instruction_panel(screen, config)

        # Progress bar
        self._draw_progress_bar(screen)

        # Completion overlay
        if self.phase_state == "complete":
            self._draw_completion_overlay(screen, config)

        # Intro overlay (dim + "Press Enter")
        if self.phase_state == "intro":
            self._draw_intro_overlay(screen, config)

    def _draw_tutorial_match(self, screen):
        """Draw pitch and entities without a full two-team match."""
        self.renderer.init_fonts()

        draw_pitch(screen)
        self.renderer.effects.draw(screen)

        if self.team_a:
            visible = [p for p in self.team_a.players if p.pos.x > -100]
            draw_players(screen, visible, self.controlled_player, self.renderer.sprite_font)

        if self.ball is not None:
            draw_ball(screen, self.ball)

        # Simple stamina bar at bottom
        self._draw_tutorial_hud(screen)
        self.renderer.effects.draw_flash(screen)

    def _draw_tutorial_hud(self, screen):
        """Minimal HUD — just stamina bar and controls hint on dark wood bar."""
        bar_y = SCREEN_HEIGHT - 50
        bar_h = 45

        # Dark wood bar
        pygame.draw.rect(screen, COLOR_DARK_WOOD, (0, bar_y, SCREEN_WIDTH, bar_h))
        for gy in range(bar_y + 2, bar_y + bar_h - 1, 4):
            pygame.draw.line(screen, COLOR_DARK_WOOD_LIGHT, (0, gy), (SCREEN_WIDTH, gy), 1)
        pygame.draw.line(screen, COLOR_GOLD_ACCENT, (0, bar_y), (SCREEN_WIDTH, bar_y), 2)

        # Stamina bar
        if self.controlled_player is not None:
            from calico.constants import (
                COLOR_UI_TEXT, COLOR_STAMINA_BG, COLOR_STAMINA_FILL,
                COLOR_STAMINA_LOW, PLAYER_STAMINA_MAX,
            )
            label = self.font_hint.render("Stamina", True, COLOR_UI_TEXT)
            screen.blit(label, (20, bar_y + 8))

            bx, bw, bh = 90, 150, 14
            by_bar = bar_y + 8
            pygame.draw.rect(screen, COLOR_STAMINA_BG, (bx, by_bar, bw, bh))
            frac = self.controlled_player.stamina / PLAYER_STAMINA_MAX
            fill_color = COLOR_STAMINA_FILL if frac > 0.3 else COLOR_STAMINA_LOW
            fw = int(bw * frac)
            if fw > 0:
                pygame.draw.rect(screen, fill_color, (bx, by_bar, fw, bh))
            pygame.draw.rect(screen, COLOR_UI_TEXT, (bx, by_bar, bw, bh), 1)

    def _draw_instruction_panel(self, screen, config):
        """Parchment instruction panel at the top of the screen."""
        pw, ph = 700, 70
        px = (SCREEN_WIDTH - pw) // 2
        py = 5

        # Parchment background
        pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, (px, py, pw, ph), border_radius=6)
        pygame.draw.rect(screen, COLOR_DARK_WOOD, (px, py, pw, ph), 2, border_radius=6)

        # Gold accents
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (px + 15, py + 4), (px + pw - 15, py + 4), 1)
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (px + 15, py + ph - 4), (px + pw - 15, py + ph - 4), 1)

        # Title
        title = self.font_title.render(config["title"], True, COLOR_DARK_WOOD)
        screen.blit(title, (px + 20, py + 6))

        # Instruction
        instr = self.font_instr.render(config["instruction"], True, (80, 65, 45))
        ir = instr.get_rect(center=(px + pw // 2, py + 36))
        screen.blit(instr, ir)

        # Key hint
        hint = self.font_hint.render(config["key_hint"], True, COLOR_GOLD_ACCENT)
        hr = hint.get_rect(center=(px + pw // 2, py + 56))
        screen.blit(hint, hr)

    def _draw_progress_bar(self, screen):
        """Dot progress indicator along the bottom."""
        total = len(PHASE_CONFIGS)
        spacing = 30
        start_x = SCREEN_WIDTH // 2 - (total - 1) * spacing // 2
        dot_y = SCREEN_HEIGHT - 18

        for i in range(total):
            x = start_x + i * spacing
            if i < self.current_phase_index:
                pygame.draw.circle(screen, COLOR_GOLD_ACCENT, (x, dot_y), 5)
            elif i == self.current_phase_index:
                pygame.draw.circle(screen, (255, 255, 255), (x, dot_y), 6)
                pygame.draw.circle(screen, COLOR_GOLD_ACCENT, (x, dot_y), 6, 2)
            else:
                pygame.draw.circle(screen, (80, 65, 45), (x, dot_y), 4)

        esc_hint = self.font_hint.render("Esc: Exit Tutorial", True, (90, 80, 65))
        screen.blit(esc_hint, (10, dot_y - 8))

    def _draw_visual_cues(self, screen):
        """Pulsing gold circle at the target location."""
        if self.target_pos is None:
            return
        # Update target position for moving entities
        phase = PHASE_CONFIGS[self.current_phase_index]["phase"]
        if phase == TutorialPhase.TACKLING and self.team_b:
            visible = [p for p in self.team_b.players if p.pos.x > -100]
            if visible:
                self.target_pos = pygame.math.Vector2(visible[0].pos)
        elif phase == TutorialPhase.PUNCHING and self.team_b:
            visible = [p for p in self.team_b.players if p.pos.x > -100]
            if visible:
                self.target_pos = pygame.math.Vector2(visible[0].pos)

        t = pygame.time.get_ticks() / 300.0
        pulse = math.sin(t * 2 * math.pi)
        radius = int(22 + pulse * 5)
        pos = (int(self.target_pos.x), int(self.target_pos.y))
        pygame.draw.circle(screen, COLOR_GOLD_ACCENT, pos, radius, 3)
        pygame.draw.circle(screen, (255, 255, 200), pos, radius - 5, 1)

    def _draw_intro_overlay(self, screen, config):
        """Dim overlay with 'Press Enter to begin' prompt."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(120)
        screen.blit(overlay, (0, 0))

        # Parchment card (wide enough for all instruction text)
        cw, ch = 700, 130
        cx = (SCREEN_WIDTH - cw) // 2
        cy = (SCREEN_HEIGHT - ch) // 2 - 20
        pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, (cx, cy, cw, ch), border_radius=8)
        pygame.draw.rect(screen, COLOR_GOLD_ACCENT, (cx, cy, cw, ch), 3, border_radius=8)

        # Phase title
        title = self.font_complete.render(config["title"], True, COLOR_DARK_WOOD)
        tr = title.get_rect(center=(SCREEN_WIDTH // 2, cy + 30))
        screen.blit(title, tr)

        # Brief description
        desc = self.font_instr.render(config["instruction"], True, (80, 65, 45))
        dr = desc.get_rect(center=(SCREEN_WIDTH // 2, cy + 65))
        screen.blit(desc, dr)

        # Hint
        enter_hint = self.font_hint.render("Press Enter to begin", True, COLOR_GOLD_ACCENT)
        er = enter_hint.get_rect(center=(SCREEN_WIDTH // 2, cy + 100))
        screen.blit(enter_hint, er)

    def _draw_completion_overlay(self, screen, config):
        """Brief celebration overlay."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(80)
        screen.blit(overlay, (0, 0))

        cw, ch = 560, 100
        cx = (SCREEN_WIDTH - cw) // 2
        cy = (SCREEN_HEIGHT - ch) // 2
        pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, (cx, cy, cw, ch), border_radius=8)
        pygame.draw.rect(screen, COLOR_GOLD_ACCENT, (cx, cy, cw, ch), 3, border_radius=8)

        text = self.font_complete.render(config["completion_text"], True, COLOR_DARK_WOOD)
        tr = text.get_rect(center=(SCREEN_WIDTH // 2, cy + 35))
        screen.blit(text, tr)

        hint = self.font_hint.render("Press Enter to continue...", True, (120, 105, 85))
        hr = hint.get_rect(center=(SCREEN_WIDTH // 2, cy + 70))
        screen.blit(hint, hr)
