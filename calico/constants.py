"""All game constants and configuration values for Calcio Storico Fiorentino."""

import pygame

# --- Display ---
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Calcio Storico Fiorentino"

# --- Pitch Dimensions (in game-world pixels) ---
PITCH_WIDTH = 1100
PITCH_HEIGHT = 550
PITCH_X = (SCREEN_WIDTH - PITCH_WIDTH) // 2
PITCH_Y = 80
PITCH_RECT = pygame.Rect(PITCH_X, PITCH_Y, PITCH_WIDTH, PITCH_HEIGHT)
PITCH_CENTER_X = PITCH_X + PITCH_WIDTH // 2
PITCH_CENTER_Y = PITCH_Y + PITCH_HEIGHT // 2

# --- Goal Dimensions ---
GOAL_DEPTH = 30
GOAL_HEIGHT = 200
GOAL_Y = PITCH_Y + (PITCH_HEIGHT - GOAL_HEIGHT) // 2

# Left goal (scored into by team attacking left)
GOAL_LEFT_RECT = pygame.Rect(PITCH_X - GOAL_DEPTH, GOAL_Y, GOAL_DEPTH, GOAL_HEIGHT)
# Right goal (scored into by team attacking right)
GOAL_RIGHT_RECT = pygame.Rect(PITCH_X + PITCH_WIDTH, GOAL_Y, GOAL_DEPTH, GOAL_HEIGHT)

# Net height above the goal wall (for missed shot detection)
NET_FENCE_HEIGHT = 40

# Behind-goal zones for detecting missed shots
BEHIND_LEFT = pygame.Rect(PITCH_X - GOAL_DEPTH - 50, PITCH_Y, 50, PITCH_HEIGHT)
BEHIND_RIGHT = pygame.Rect(PITCH_X + PITCH_WIDTH + GOAL_DEPTH, PITCH_Y, 50, PITCH_HEIGHT)

# --- Colors ---
COLOR_SAND = (222, 195, 154)
COLOR_SAND_DARK = (200, 175, 135)
COLOR_SAND_LIGHT = (235, 210, 170)
COLOR_FENCE = (101, 67, 33)
COLOR_GOAL_NET = (255, 255, 255)
COLOR_GOAL_POST = (180, 150, 100)
COLOR_LINE = (180, 160, 120)
COLOR_UI_BG = (30, 30, 30)
COLOR_UI_TEXT = (240, 240, 240)
COLOR_UI_ACCENT = (200, 160, 80)
COLOR_HUD_BG = (20, 20, 20)
COLOR_STAMINA_BG = (60, 60, 60)
COLOR_STAMINA_FILL = (80, 200, 80)
COLOR_STAMINA_LOW = (200, 80, 80)
COLOR_HIGHLIGHT = (255, 255, 100)
COLOR_STUN_STARS = (255, 255, 0)

# --- Renaissance Palette ---
COLOR_PARCHMENT = (235, 220, 190)
COLOR_PARCHMENT_DARK = (200, 185, 155)
COLOR_DARK_WOOD = (55, 35, 20)
COLOR_DARK_WOOD_LIGHT = (75, 50, 30)
COLOR_AGED_CHALK = (210, 200, 175)
COLOR_AGED_CHALK_ALPHA = 160
COLOR_ROPE = (160, 130, 80)
COLOR_GOLD_ACCENT = (200, 170, 60)
COLOR_GOLD_DARK = (150, 120, 40)

# --- Rendering Constants ---
PITCH_FENCE_WIDTH = 8
PITCH_NOISE_DENSITY = 0.15
MOVEMENT_DUST_INTERVAL = 0.08
BALL_TRAIL_LENGTH = 8

# Team colors (primary, secondary/trim)
TEAM_COLORS = {
    "azzurri": {
        "primary": (30, 100, 200),
        "secondary": (150, 200, 255),
        "crest_accent": (200, 170, 50),
        "name": "Azzurri",
        "quarter": "Santa Croce",
        "banner": "Azzurri.png",
    },
    "bianchi": {
        "primary": (220, 220, 220),
        "secondary": (160, 160, 160),
        "crest_accent": (180, 180, 200),
        "name": "Bianchi",
        "quarter": "Santo Spirito",
        "banner": "Bianchi.png",
    },
    "rossi": {
        "primary": (200, 30, 30),
        "secondary": (255, 130, 130),
        "crest_accent": (210, 180, 50),
        "name": "Rossi",
        "quarter": "Santa Maria Novella",
        "banner": "Rossi.png",
    },
    "verdi": {
        "primary": (30, 160, 50),
        "secondary": (130, 255, 130),
        "crest_accent": (200, 175, 55),
        "name": "Verdi",
        "quarter": "San Giovanni",
        "banner": "Verdi.png",
    },
}

TEAM_IDS = list(TEAM_COLORS.keys())

# Per-team stat modifiers — subtle multipliers that give each team a distinct feel
TEAM_MODIFIERS = {
    "azzurri":  {"speed": 0.95, "strength": 1.0,  "stamina": 1.1,  "label": "Defensive",  "desc": "Disciplined and tireless defenders"},
    "bianchi":  {"speed": 1.0,  "strength": 1.0,  "stamina": 1.0,  "label": "Balanced",   "desc": "Well-rounded and reliable"},
    "rossi":    {"speed": 0.95, "strength": 1.15, "stamina": 0.9,  "label": "Aggressive", "desc": "Powerful brawlers, hit hard"},
    "verdi":    {"speed": 1.1,  "strength": 0.9,  "stamina": 0.95, "label": "Fast",       "desc": "Quick and elusive attackers"},
}

# --- Player Count and Positions ---
TEAM_SIZE = 7

POSITION_DISTRIBUTION = {
    "datore_indietro": 1,  # Goalkeeper
    "datore_innanzi": 1,   # Fullback / defender
    "sconciatore": 2,      # Halfback / enforcer
    "corridore": 3,        # Forward / striker
}

# --- Player Stats ---
PLAYER_RADIUS = 12
PLAYER_SPEED = 1.8
PLAYER_SPRINT_SPEED = 2.8
PLAYER_STAMINA_MAX = 100.0
PLAYER_STAMINA_DRAIN = 0.25
PLAYER_STAMINA_REGEN = 0.12
PLAYER_CARRY_SPEED_MULT = 0.85  # Speed penalty when carrying ball

# Position-specific stat multipliers
POSITION_STATS = {
    "datore_indietro": {"speed": 0.85, "strength": 1.0, "tackle_range": 1.0},
    "datore_innanzi":  {"speed": 0.90, "strength": 1.15, "tackle_range": 1.2},
    "sconciatore":     {"speed": 1.0,  "strength": 1.25, "tackle_range": 1.3},
    "corridore":       {"speed": 1.15, "strength": 0.85, "tackle_range": 0.9},
}

# Position short names for display
POSITION_SHORT_NAMES = {
    "datore_indietro": "GK",
    "datore_innanzi": "FB",
    "sconciatore": "HB",
    "corridore": "FW",
}

# --- Combat ---
PUNCH_RANGE = 30
PUNCH_COOLDOWN = 0.8
PUNCH_STUN_DURATION = 1.0
PUNCH_CONE_HALF_ANGLE = 45  # degrees

TACKLE_RANGE = 45
TACKLE_COOLDOWN = 1.5
TACKLE_STUN_DURATION = 1.5
TACKLE_SELF_RECOVERY = 0.5
TACKLE_LUNGE_SPEED = 5.0
TACKLE_LUNGE_DURATION = 0.2
TACKLE_CONE_HALF_ANGLE = 60  # degrees

COMBAT_KNOCKBACK = 12

# --- Ball ---
BALL_RADIUS = 8
BALL_COLOR = (255, 240, 60)
BALL_OUTLINE_COLOR = (180, 120, 0)
BALL_GLOW_COLOR = (255, 255, 150)
BALL_FRICTION = 0.97
BALL_PICKUP_RANGE = 22
BALL_PASS_SPEED = 4.5
BALL_SHOT_SPEED = 6.5
BALL_LOOSE_SPEED = 3.5
BALL_GRACE_PERIOD = 0.5  # seconds after knock-loose before re-grab
BALL_BOUNCE_DAMPING = 0.7  # velocity multiplier on fence bounce

# --- Scoring ---
CACCIA_POINTS = 1.0
MISSED_SHOT_PENALTY = 0.5
GOAL_CELEBRATION_DURATION = 3.0

# --- Match ---
MATCH_DURATION = 180  # seconds (3 minutes arcade)
KICKOFF_DELAY = 2.0

# --- AI ---
AI_REACTION_DELAY = 0.15
AI_PASS_ACCURACY = 0.85
AI_SHOT_ACCURACY = 0.70
AI_PASS_CONE_HALF_ANGLE = 60  # degrees
AI_SHOOT_DISTANCE = 250  # pixels — how close to goal before shooting
AI_CHASE_BALL_DISTANCE = 300  # how far a player will go to chase ball
AI_AGGRESSION = {
    "datore_indietro": 0.1,
    "datore_innanzi": 0.3,
    "sconciatore": 0.6,
    "corridore": 0.2,
}

AI_DIFFICULTY_PRESETS = {
    "easy":   {"pass_accuracy": 0.65, "shot_accuracy": 0.50, "aggression_mult": 0.5},
    "normal": {"pass_accuracy": 0.85, "shot_accuracy": 0.70, "aggression_mult": 1.0},
    "hard":   {"pass_accuracy": 0.95, "shot_accuracy": 0.85, "aggression_mult": 1.5},
}

# --- Input Mapping ---
KEYS = {
    "up": pygame.K_w,
    "down": pygame.K_s,
    "left": pygame.K_a,
    "right": pygame.K_d,
    "sprint": pygame.K_LSHIFT,
    "pass": pygame.K_j,
    "shoot": pygame.K_k,
    "punch": pygame.K_l,
    "tackle": pygame.K_SEMICOLON,
    "switch": pygame.K_SPACE,
}

# --- Formation positions (fraction of pitch, 0-1) ---
# Positions when attacking RIGHT (x increases toward opponent goal)
FORMATION_ATTACKING_RIGHT = {
    "datore_indietro": [(0.08, 0.5)],
    "datore_innanzi": [(0.22, 0.5)],
    "sconciatore": [(0.42, 0.35), (0.42, 0.65)],
    "corridore": [(0.65, 0.25), (0.65, 0.5), (0.65, 0.75)],
}

# When attacking LEFT, x values are mirrored (1 - x)
