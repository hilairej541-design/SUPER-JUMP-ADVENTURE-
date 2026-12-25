
import pygame
import sys
import random
import math
import json
import os

pygame.init()

# Audio procedural : aucun fichier son externe requis.
try:
    if not pygame.mixer.get_init():
        pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    AUDIO_READY = True
except pygame.error:
    AUDIO_READY = False

SOUND_ENABLED = True

def make_tone(frequency, duration=0.12, volume=0.22):
    if not AUDIO_READY:
        return None
    import array
    sample_rate = 22050
    count = int(sample_rate * duration)
    samples = array.array("h")
    for i in range(count):
        fade = min(1.0, i / 180, (count - i) / 500)
        value = int(32767 * volume * max(0, fade) * math.sin(2 * math.pi * frequency * i / sample_rate))
        samples.append(value)
    return pygame.mixer.Sound(buffer=samples.tobytes())

SOUNDS = {
    "coin": make_tone(1050, 0.09, 0.18),
    "jump": make_tone(520, 0.11, 0.16),
    "attack": make_tone(240, 0.08, 0.16),
    "hit": make_tone(150, 0.18, 0.20),
    "level": make_tone(760, 0.22, 0.18),
    "victory": make_tone(880, 0.45, 0.20),
}

def play_sound(name):
    sound = SOUNDS.get(name)
    if SOUND_ENABLED and sound is not None:
        try:
            sound.play()
        except pygame.error:
            pass

# =========================================
# CONFIGURATION
# =========================================

screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()

pygame.display.set_caption("SUPER JUMP ADVENTURE")
clock = pygame.time.Clock()

font = pygame.font.SysFont(None, 34)
big_font = pygame.font.SysFont(None, 65)
title_font = pygame.font.SysFont(None, 75)

# COULEURS
SKY = (105, 195, 255)
GREEN = (65, 180, 65)
BLUE = (35, 105, 240)
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
YELLOW = (255, 210, 30)
RED = (240, 55, 40)
BROWN = (130, 80, 40)
ORANGE = (255, 120, 20)
PURPLE = (130, 45, 180)
DARK = (20, 35, 75)

# =========================================
# ETAT DU JEU
# =========================================

game_state = "menu"

# Sauvegarde locale du meilleur score
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saves", "progress.json")
best_score = 0
unlocked_level = 1
diamonds = 0
owned_skins = [0]
selected_skin = 0
mission_claimed = False
mission_gems = 0
mission_kills = 0

def load_progress():
    global best_score, unlocked_level, diamonds, owned_skins, selected_skin, mission_claimed
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        best_score = int(data.get("best_score", 0))
        unlocked_level = max(1, min(5, int(data.get("unlocked_level", 1))))
        diamonds = max(0, int(data.get("diamonds", 0)))
        owned_skins = [int(x) for x in data.get("owned_skins", [0]) if int(x) in range(4)] or [0]
        selected_skin = int(data.get("selected_skin", 0))
        if selected_skin not in owned_skins:
            selected_skin = 0
        mission_claimed = bool(data.get("mission_claimed", False))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        best_score = 0
        unlocked_level = 1
        diamonds = 0
        owned_skins = [0]
        selected_skin = 0
        mission_claimed = False

def save_progress():
    global best_score, unlocked_level
    best_score = max(best_score, score)
    try:
        os.makedirs(os.path.dirname(SAVE_FILE), exist_ok=True)
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump({"best_score": best_score, "unlocked_level": unlocked_level, "diamonds": diamonds, "owned_skins": owned_skins, "selected_skin": selected_skin, "mission_claimed": mission_claimed}, f, indent=2)
    except OSError:
        pass

load_progress()

# =========================================
# MONDE
# =========================================

ground_y = H - 65
world_width = 4500
level = 1
victory = False
last_level = 1
level_notice_until = 0

pits = [
    (850, 150),
    (1550, 180),
    (2450, 180),
    (3500, 200)
]

platforms = [
    pygame.Rect(350, ground_y-110, 150, 20),
    pygame.Rect(650, ground_y-180, 150, 20),
    pygame.Rect(1100, ground_y-120, 180, 20),
    pygame.Rect(1400, ground_y-200, 150, 20),
    pygame.Rect(1900, ground_y-130, 180, 20),
    pygame.Rect(2250, ground_y-200, 160, 20),
    pygame.Rect(2800, ground_y-130, 200, 20),
    pygame.Rect(3200, ground_y-190, 180, 20),
    pygame.Rect(3900, ground_y-140, 180, 20)
]

spikes = [
    pygame.Rect(500, ground_y-25, 55, 25),
    pygame.Rect(1200, ground_y-25, 65, 25),
    pygame.Rect(2050, ground_y-25, 65, 25),
    pygame.Rect(3000, ground_y-25, 65, 25),
    pygame.Rect(4100, ground_y-25, 65, 25)
]

# =========================================
# PIECES
# =========================================

coin_positions = [
    (400, ground_y-155),
    (700, ground_y-235),
    (1150, ground_y-165),
    (1450, ground_y-255),
    (1950, ground_y-175),
    (2300, ground_y-255),
    (2850, ground_y-175),
    (3250, ground_y-245),
    (3950, ground_y-185)
]

def create_coins():
    return [
        pygame.Rect(x, y, 22, 22)
        for x, y in coin_positions
    ]

coins = create_coins()
diamond_positions = [(520, ground_y-155), (980, ground_y-205), (1680, ground_y-245), (2600, ground_y-190), (3650, ground_y-220)]
def create_diamonds():
    return [pygame.Rect(x, y, 22, 26) for x, y in diamond_positions]
diamonds_world = create_diamonds()

# =========================================
# MONSTRES
# =========================================

enemy_positions = [600, 1350, 2000, 2850, 3800]

def create_enemies():
    result = []

    for x in enemy_positions:
        result.append({
            "rect": pygame.Rect(x, ground_y-40, 42, 40),
            "min": x-80,
            "max": x+80,
            "direction": 1,
            "speed": 2
        })

    return result

enemies = create_enemies()

# =========================================
# PERSONNAGE
# =========================================

player = pygame.Rect(100, ground_y-52, 42, 52)

speed = 6
gravity = 0.7
jump_power = -14

vx = 0
vy = 0
on_ground = False
facing = 1

# COMBAT
attack_until = 0
next_attack = 0
attack_duration = 180
attack_cooldown = 350
power_ready_at = 0
power_effect_until = 0
power_cooldown = 6000
boss = {"rect": pygame.Rect(world_width-190, ground_y-92, 82, 92), "hp": 6, "max_hp": 6, "alive": True}

# SCORE
camera = 0
score = 0
lives = 3
game_over = False
invulnerable_until = 0

# =========================================
# BOUTONS
# =========================================

def update_buttons():

    global left_btn, right_btn
    global jump_btn, attack_btn, power_btn, start_btn, pause_btn, resume_btn, menu_btn, settings_btn, back_btn, levels_btn, level_select_buttons, shop_btn, missions_btn

    left_btn = pygame.Rect(20, H-120, 100, 95)
    right_btn = pygame.Rect(135, H-120, 100, 95)

    jump_btn = pygame.Rect(W-115, H-120, 100, 95)
    attack_btn = pygame.Rect(W-235, H-120, 100, 95)
    power_btn = pygame.Rect(W//2-50, H-120, 100, 95)

    pause_btn = pygame.Rect(W-72, 18, 54, 48)
    resume_btn = pygame.Rect(W//2-130, H//2+10, 260, 65)
    menu_btn = pygame.Rect(W//2-130, H//2+90, 260, 65)
    settings_btn = pygame.Rect(W//2-130, H-112, 260, 52)
    back_btn = pygame.Rect(W//2-130, H//2+125, 260, 65)
    levels_btn = pygame.Rect(W//2-130, H-175, 260, 52)
    shop_btn = pygame.Rect(20, 18, 125, 48)
    missions_btn = pygame.Rect(W-145, 18, 125, 48)
    level_select_buttons = [pygame.Rect(W//2-135 + (i%2)*145, H//3+((i//2)-1)*82, 125, 62) for i in range(5)]

    start_btn = pygame.Rect(
        W//2-130,
        H//2+35,
        260,
        80
    )

update_buttons()

# MULTITOUCH
touches = {}
mouse_down = False
mouse_pos = (0, 0)

# =========================================
# ECRAN D'ACCUEIL
# =========================================

menu_clouds = [
    [100, 100, 1],
    [350, 180, 0.7],
    [650, 110, 1.2],
    [900, 200, 0.8]
]

menu_coins = [
    [150, 350],
    [W-150, 300],
    [W//2, 180]
]

def draw_menu():

    now = pygame.time.get_ticks()

    screen.fill(SKY)

    # Soleil
    pygame.draw.circle(
        screen, YELLOW,
        (W-90, 85), 45
    )

    # Montagnes
    for i in range(5):

        x = int(i*350-(now*0.025)%350)

        pygame.draw.polygon(
            screen,
            (75, 155, 125),
            [
                (x, H),
                (x+170, H//2),
                (x+350, H)
            ]
        )

    # Nuages animés
    for cloud in menu_clouds:

        cloud[0] -= cloud[2]

        if cloud[0] < -100:
            cloud[0] = W+100

        x = int(cloud[0])
        y = int(cloud[1])

        pygame.draw.circle(screen, WHITE, (x, y), 25)
        pygame.draw.circle(screen, WHITE, (x+30, y-12), 30)
        pygame.draw.circle(screen, WHITE, (x+60, y), 25)

    # Sol
    pygame.draw.rect(
        screen, GREEN,
        (0, H-55, W, 55)
    )

    # TITRE — présentation renforcée
    title = title_font.render(
        "SUPER JUMP", True, WHITE
    )

    subtitle = big_font.render(
        "ADVENTURE", True, YELLOW
    )

    shadow = title_font.render(
        "SUPER JUMP", True, DARK
    )

    screen.blit(
        shadow,
        (W//2-title.get_width()//2+4, H//4+4)
    )

    screen.blit(
        title,
        (W//2-title.get_width()//2, H//4)
    )

    screen.blit(
        subtitle,
        (W//2-subtitle.get_width()//2, H//4+75)
    )

    # PETIT PERSONNAGE
    bob = int(math.sin(now*0.005)*8)

    pygame.draw.rect(
        screen, BLUE,
        (W//2-22, H//2-15+bob, 44, 55),
        border_radius=12
    )

    pygame.draw.circle(
        screen, WHITE,
        (W//2-10, H//2+3+bob), 7
    )

    pygame.draw.circle(
        screen, WHITE,
        (W//2+10, H//2+3+bob), 7
    )

    # BOUTON START
    pulse = int(math.sin(now*0.006)*4)

    button = start_btn.inflate(pulse, pulse)

    pygame.draw.rect(
        screen, (20, 95, 45),
        button.move(0, 6),
        border_radius=20
    )

    pygame.draw.rect(
        screen, YELLOW,
        button,
        border_radius=20
    )

    start_text = big_font.render(
        "START GAME", True, BLACK
    )

    screen.blit(
        start_text,
        (
            button.centerx-start_text.get_width()//2,
            button.centery-start_text.get_height()//2
        )
    )

    pygame.draw.rect(screen, (35, 115, 190), shop_btn, border_radius=12)
    shop_label = font.render("BOUTIQUE", True, WHITE)
    screen.blit(shop_label, (shop_btn.centerx-shop_label.get_width()//2, shop_btn.centery-shop_label.get_height()//2))
    pygame.draw.rect(screen, (120, 75, 175), missions_btn, border_radius=12)
    mission_label = font.render("MISSIONS", True, WHITE)
    screen.blit(mission_label, (missions_btn.centerx-mission_label.get_width()//2, missions_btn.centery-mission_label.get_height()//2))
    gems_label = font.render("DIAMANTS : "+str(diamonds), True, WHITE)
    screen.blit(gems_label, (W//2-gems_label.get_width()//2, H-250))

    version_label = font.render("EDITION MOBILE  •  V8", True, DARK)
    screen.blit(version_label, (W//2-version_label.get_width()//2, H//4+145))

    # RECORD PERSONNEL
    record = font.render("RECORD : "+str(best_score), True, WHITE)
    screen.blit(record, (W//2-record.get_width()//2, H-220))

    pygame.draw.rect(screen, (30, 115, 175), levels_btn, border_radius=15)
    levels_label = font.render("CHOISIR UN NIVEAU", True, WHITE)
    screen.blit(levels_label, (levels_btn.centerx-levels_label.get_width()//2, levels_btn.centery-levels_label.get_height()//2))

    # BOUTON PARAMETRES
    pygame.draw.rect(screen, DARK, settings_btn, border_radius=16)
    settings_text = font.render("PARAMETRES / AIDE", True, WHITE)
    screen.blit(settings_text, (settings_btn.centerx-settings_text.get_width()//2,
                                settings_btn.centery-settings_text.get_height()//2))

    # INDICATION
    info = font.render(
        "TOUCH TO PLAY",
        True, WHITE
    )

    screen.blit(
        info,
        (W//2-info.get_width()//2, H-58)
    )


# =========================================
# FONCTIONS DU JEU
# =========================================

_gradient_cache = {}

def draw_vertical_gradient(surface, top, bottom):
    """Fond dégradé précalculé : on le construit une seule fois par taille."""
    width, height = surface.get_size()
    key = (width, height, top, bottom)
    gradient = _gradient_cache.get(key)
    if gradient is None:
        gradient = pygame.Surface((width, height)).convert()
        denominator = max(1, height - 1)
        for y in range(height):
            t = y / denominator
            color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
            pygame.draw.line(gradient, color, (0, y), (width, y))
        _gradient_cache.clear()
        _gradient_cache[key] = gradient
    surface.blit(gradient, (0, 0))


def draw_cloud(surface, x, y, scale=1.0):
    cloud_color = (245, 250, 255)
    for ox, oy, radius in [(0, 8, 19), (23, 0, 25), (49, 9, 19)]:
        pygame.draw.circle(surface, cloud_color,
                           (int(x + ox*scale), int(y + oy*scale)),
                           int(radius*scale))


def draw_background():
    # Ciel en dégradé et décor à plusieurs profondeurs pour donner du relief.
    draw_vertical_gradient(screen, (75, 175, 250), (205, 235, 255))
    now = pygame.time.get_ticks()
    pygame.draw.circle(screen, (255, 224, 105), (W-90, 82), 48)
    pygame.draw.circle(screen, (255, 242, 175), (W-90, 82), 38)

    # Nuages défilants
    for i in range(6):
        x = int((i*260 - camera*0.16 + now*0.012) % (W+180)) - 80
        draw_cloud(screen, x, 95 + (i%3)*48, 0.72 + (i%2)*0.18)

    # Montagnes lointaines
    for i in range(-1, 6):
        x = int(i*310 - (camera*0.18)%310)
        pygame.draw.polygon(screen, (135, 190, 190),
                            [(x, ground_y), (x+155, H//3), (x+330, ground_y)])
    # Collines proches
    for i in range(-1, 7):
        x = int(i*250 - (camera*0.32)%250)
        pygame.draw.ellipse(screen, (90, 180, 115), (x, ground_y-75, 330, 145))

    # Sol texturé
    pygame.draw.rect(screen, (66, 176, 78), (0, ground_y, W, H-ground_y))
    pygame.draw.rect(screen, (115, 215, 100), (0, ground_y, W, 9))
    for i in range(18):
        x = int((i*83-camera*0.55) % (W+30))
        pygame.draw.line(screen, (48, 145, 66), (x, ground_y+20), (x+12, ground_y+31), 3)


def reset_player():

    global vx, vy, invulnerable_until

    player.x = max(100, int(camera)+100)
    player.y = ground_y-52

    vx = 0
    vy = 0

    invulnerable_until = pygame.time.get_ticks()+1500


def restart(start_level=1):

    global lives, score, camera
    global game_over, coins, enemies, diamonds_world
    global vx, vy, attack_until, next_attack, boss, power_ready_at, power_effect_until
    global level, victory, last_level, level_notice_until

    lives = 3
    score = 0
    camera = 0
    game_over = False
    victory = False
    level = max(1, min(5, int(start_level)))
    last_level = 1
    level_notice_until = 0

    player.x = (level-1)*900 + 100
    camera = max(0, player.x-W//3)
    player.y = ground_y-52

    vx = 0
    vy = 0

    attack_until = 0
    next_attack = 0

    coins = create_coins()
    diamonds_world = create_diamonds()
    enemies = create_enemies()
    boss = {"rect": pygame.Rect(world_width-190, ground_y-92, 82, 92), "hp": 6, "max_hp": 6, "alive": True}
    power_ready_at = 0
    power_effect_until = 0


def lose_life():

    global lives, game_over

    lives -= 1

    if lives <= 0:
        game_over = True
    else:
        reset_player()


def draw_player(px, now):
    # Personnage redessiné avec ombre, bottes, corps, visage et petit reflet.
    if now > invulnerable_until or now//150 % 2 == 0:
        bob = int(math.sin(now*0.012)*2) if on_ground else 0
        x, y = int(px), int(player.y + bob)
        pygame.draw.ellipse(screen, (35, 75, 105), (x+3, y+47, 38, 9))
        # Jambes animees : alternance en course, pose stable a l'arret.
        moving = abs(vx) > 0 and on_ground
        stride = int(math.sin(now * 0.025) * 5) if moving else 0
        pygame.draw.line(screen, (25, 55, 145), (x+13, y+37), (x+12-stride, y+46), 7)
        pygame.draw.line(screen, (25, 55, 145), (x+29, y+37), (x+29+stride, y+46), 7)
        pygame.draw.ellipse(screen, (30, 35, 55), (x+4-stride, y+42, 17, 8))
        pygame.draw.ellipse(screen, (30, 35, 55), (x+21+stride, y+42, 17, 8))
        # corps
        skin_color = SKINS[selected_skin]["color"]
        pygame.draw.rect(screen, skin_color, (x+2, y+17, 38, 27), border_radius=10)
        highlight = tuple(min(255, c+55) for c in skin_color)
        pygame.draw.rect(screen, highlight, (x+5, y+19, 12, 19), border_radius=5)
        # tête
        pygame.draw.circle(screen, (255, 205, 155), (x+21, y+13), 15)
        pygame.draw.arc(screen, (35, 45, 75), (x+6, y-2, 30, 25), math.pi, 2*math.pi, 5)
        eye_shift = 2 if facing == 1 else -2
        pygame.draw.circle(screen, WHITE, (x+15+eye_shift, y+13), 5)
        pygame.draw.circle(screen, WHITE, (x+27+eye_shift, y+13), 5)
        pygame.draw.circle(screen, BLACK, (x+16+eye_shift, y+14), 2)
        pygame.draw.circle(screen, BLACK, (x+28+eye_shift, y+14), 2)

    if now < attack_until:
        sword_x = px+38 if facing == 1 else px-55
        sword_y = player.y+25
        pygame.draw.line(screen, (35, 45, 65), (sword_x, sword_y),
                         (sword_x+45*facing, sword_y-15), 9)
        pygame.draw.line(screen, (225, 245, 255), (sword_x, sword_y),
                         (sword_x+45*facing, sword_y-15), 5)
        pygame.draw.line(screen, (245, 190, 65), (sword_x-5*facing, sword_y+7),
                         (sword_x+7*facing, sword_y-5), 5)


def draw_buttons():

    pygame.draw.rect(screen, (50, 60, 90), left_btn, border_radius=18)
    pygame.draw.rect(screen, (50, 60, 90), right_btn, border_radius=18)
    pygame.draw.rect(screen, YELLOW, jump_btn, border_radius=22)
    pygame.draw.rect(screen, RED, attack_btn, border_radius=22)
    pygame.draw.rect(screen, (30, 170, 220), power_btn, border_radius=22)

    screen.blit(big_font.render("<", True, WHITE), (left_btn.x+30, left_btn.y+15))
    screen.blit(big_font.render(">", True, WHITE), (right_btn.x+30, right_btn.y+15))
    screen.blit(font.render("JUMP", True, BLACK), (jump_btn.x+18, jump_btn.y+36))
    screen.blit(font.render("ATK", True, WHITE), (attack_btn.x+30, attack_btn.y+36))
    screen.blit(font.render("POWER", True, WHITE), (power_btn.x+10, power_btn.y+36))


# =========================================
# CHANGEMENT D'ORIENTATION
# =========================================

def update_screen_dimensions():

    global W, H, ground_y
    global coin_positions

    old_ground_y = ground_y

    W, H = screen.get_size()
    ground_y = H-65

    delta_y = ground_y-old_ground_y

    for p in platforms:
        p.y += delta_y

    for spike in spikes:
        spike.y += delta_y

    for coin in coins:
        coin.y += delta_y

    coin_positions = [
        (x, y+delta_y)
        for x, y in coin_positions
    ]

    for enemy in enemies:
        enemy["rect"].y += delta_y

    player.y += delta_y

    update_buttons()

    print("DIMENSIONS :", W, "x", H)


def draw_pause():
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((5, 12, 30, 205))
    screen.blit(overlay, (0, 0))
    title = title_font.render("PAUSE", True, YELLOW)
    screen.blit(title, (W//2-title.get_width()//2, H//2-100))
    pygame.draw.rect(screen, GREEN, resume_btn, border_radius=16)
    pygame.draw.rect(screen, BLUE, menu_btn, border_radius=16)
    t1 = font.render("REPRENDRE", True, WHITE)
    t2 = font.render("MENU PRINCIPAL", True, WHITE)
    screen.blit(t1, (resume_btn.centerx-t1.get_width()//2, resume_btn.centery-t1.get_height()//2))
    screen.blit(t2, (menu_btn.centerx-t2.get_width()//2, menu_btn.centery-t2.get_height()//2))

def draw_level_select():
    screen.fill((18, 35, 72))
    title = title_font.render("CHOIX DU NIVEAU", True, YELLOW)
    screen.blit(title, (W//2-title.get_width()//2, H//7))
    for index, rect in enumerate(level_select_buttons, start=1):
        unlocked = index <= unlocked_level
        color = (35, 155, 95) if unlocked else (75, 80, 95)
        pygame.draw.rect(screen, color, rect, border_radius=14)
        label = big_font.render(str(index) if unlocked else "LOCK", True, WHITE)
        screen.blit(label, (rect.centerx-label.get_width()//2, rect.centery-label.get_height()//2))
    pygame.draw.rect(screen, BLUE, back_btn, border_radius=14)
    label = font.render("RETOUR", True, WHITE)
    screen.blit(label, (back_btn.centerx-label.get_width()//2, back_btn.centery-label.get_height()//2))

def draw_settings():
    screen.fill(DARK)
    title = title_font.render("PARAMETRES", True, YELLOW)
    screen.blit(title, (W//2-title.get_width()//2, H//5))
    lines = [
        "COMMANDES",
        "GAUCHE / DROITE : DEPLACER",
        "SAUT : BOUTON JAUNE OU ESPACE",
        "ATTAQUE : BOUTON ROUGE OU X",
        "PAUSE : BOUTON II OU P",
        "OBJECTIF : ATTEINDRE LA FIN DES 5 NIVEAUX",
        "MEILLEUR SCORE : "+str(best_score)
    ]
    y = H//3
    for index, line in enumerate(lines):
        color = YELLOW if index == 0 else WHITE
        rendered = font.render(line, True, color)
        screen.blit(rendered, (W//2-rendered.get_width()//2, y))
        y += 42
    pygame.draw.rect(screen, BLUE, back_btn, border_radius=16)
    label = font.render("RETOUR", True, WHITE)
    screen.blit(label, (back_btn.centerx-label.get_width()//2,
                         back_btn.centery-label.get_height()//2))

# =========================================
# BOUTIQUE ET MISSIONS V7
# =========================================
SKINS = [
    {"name": "CLASSIQUE", "color": (20, 92, 220), "cost": 0},
    {"name": "EMERAUDE", "color": (20, 165, 105), "cost": 10},
    {"name": "FLAMME", "color": (225, 85, 35), "cost": 20},
    {"name": "VIOLET", "color": (145, 65, 205), "cost": 30},
]
shop_cards = [pygame.Rect(W//2-240 + i*122, H//2-45, 108, 150) for i in range(4)]
mission_claim_btn = pygame.Rect(W//2-135, H//2+105, 270, 58)

def draw_shop():
    screen.fill((17, 29, 62))
    title = title_font.render("BOUTIQUE DE HEROS", True, YELLOW)
    screen.blit(title, (W//2-title.get_width()//2, H//6))
    wallet = font.render("DIAMANTS : "+str(diamonds), True, WHITE)
    screen.blit(wallet, (W//2-wallet.get_width()//2, H//6+58))
    for i, rect in enumerate(shop_cards):
        skin = SKINS[i]
        pygame.draw.rect(screen, (45, 58, 92), rect, border_radius=14)
        pygame.draw.rect(screen, skin["color"], (rect.centerx-22, rect.y+20, 44, 55), border_radius=12)
        pygame.draw.circle(screen, (255, 210, 165), (rect.centerx, rect.y+18), 15)
        label = font.render(skin["name"], True, WHITE)
        screen.blit(label, (rect.centerx-label.get_width()//2, rect.y+88))
        status = "EQUIPE" if selected_skin == i else ("OBTENU" if i in owned_skins else str(skin["cost"])+" ♦")
        status_s = font.render(status, True, YELLOW)
        screen.blit(status_s, (rect.centerx-status_s.get_width()//2, rect.y+118))
    pygame.draw.rect(screen, BLUE, back_btn, border_radius=14)
    label = font.render("RETOUR", True, WHITE)
    screen.blit(label, (back_btn.centerx-label.get_width()//2, back_btn.centery-label.get_height()//2))

def draw_missions():
    screen.fill((24, 42, 72))
    title = title_font.render("MISSIONS", True, YELLOW)
    screen.blit(title, (W//2-title.get_width()//2, H//5))
    rows = ["COLLECTER 5 DIAMANTS : "+str(min(mission_gems, 5))+"/5", "ELIMINER 3 MONSTRES : "+str(min(mission_kills, 3))+"/3"]
    y = H//2-55
    for row in rows:
        label = font.render(row, True, WHITE)
        screen.blit(label, (W//2-label.get_width()//2, y))
        y += 48
    done = mission_gems >= 5 and mission_kills >= 3
    claim_text = "RECOMPENSE RECUPEREE" if mission_claimed else ("RECLAMER 15 DIAMANTS" if done else "MISSION EN COURS")
    pygame.draw.rect(screen, GREEN if done and not mission_claimed else (85, 90, 105), mission_claim_btn, border_radius=14)
    label = font.render(claim_text, True, WHITE)
    screen.blit(label, (mission_claim_btn.centerx-label.get_width()//2, mission_claim_btn.centery-label.get_height()//2))
    pygame.draw.rect(screen, BLUE, back_btn, border_radius=14)
    label = font.render("RETOUR", True, WHITE)
    screen.blit(label, (back_btn.centerx-label.get_width()//2, back_btn.centery-label.get_height()//2))

# =========================================
# BOUCLE PRINCIPALE
# =========================================

running = True
selected_level = 1

while running:

    clock.tick(60)

    move_left = False
    move_right = False
    do_jump = False
    do_attack = False
    do_power = False
    restart_touch = False
    start_game = False
    requested_level = None

    # EVENEMENTS
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_RETURN and game_state == "menu":
                start_game = True
            if event.key == pygame.K_l and game_state == "menu":
                game_state = "level_select"
            if event.key == pygame.K_b and game_state == "menu": game_state = "shop"
            if event.key == pygame.K_m and game_state == "menu": game_state = "missions"
            if event.key == pygame.K_ESCAPE:
                if game_state == "playing":
                    game_state = "paused"
                elif game_state in ("paused", "settings"):
                    game_state = "menu" if game_state == "settings" else "playing"
            if event.key == pygame.K_p:
                if game_state == "playing":
                    game_state = "paused"
                elif game_state == "paused":
                    game_state = "playing"

        elif event.type == pygame.VIDEORESIZE:
            update_screen_dimensions()

        elif event.type == pygame.FINGERDOWN:

            pos = (int(event.x*W), int(event.y*H))
            touches[event.finger_id] = pos

            if game_state == "menu" and start_btn.collidepoint(pos):
                start_game = True
            elif game_state == "menu" and levels_btn.collidepoint(pos):
                game_state = "level_select"
            elif game_state == "level_select":
                if back_btn.collidepoint(pos):
                    game_state = "menu"
                else:
                    for idx, rect in enumerate(level_select_buttons, start=1):
                        if rect.collidepoint(pos) and idx <= unlocked_level:
                            requested_level = idx
                            start_game = True
                            game_state = "menu"
                            break
            elif game_state == "menu" and shop_btn.collidepoint(pos):
                game_state = "shop"
            elif game_state == "menu" and missions_btn.collidepoint(pos):
                game_state = "missions"
            elif game_state == "shop":
                if back_btn.collidepoint(pos): game_state = "menu"
                else:
                    for i, rect in enumerate(shop_cards):
                        if rect.collidepoint(pos):
                            if i in owned_skins: selected_skin = i
                            elif diamonds >= SKINS[i]["cost"]:
                                diamonds -= SKINS[i]["cost"]
                                owned_skins.append(i); selected_skin = i; save_progress()
            elif game_state == "missions":
                if back_btn.collidepoint(pos): game_state = "menu"
                elif mission_claim_btn.collidepoint(pos) and not mission_claimed and mission_gems >= 5 and mission_kills >= 3:
                    diamonds += 15; mission_claimed = True; save_progress()
            elif game_state == "menu" and settings_btn.collidepoint(pos):
                game_state = "settings"
            elif game_state == "settings" and back_btn.collidepoint(pos):
                game_state = "menu"
            elif game_state == "playing" and pause_btn.collidepoint(pos):
                game_state = "paused"
                touches.clear()
            elif game_state == "paused":
                if resume_btn.collidepoint(pos):
                    game_state = "playing"
                elif menu_btn.collidepoint(pos):
                    game_state = "menu"

            restart_touch = True

        elif event.type == pygame.FINGERMOTION:

            touches[event.finger_id] = (
                int(event.x*W),
                int(event.y*H)
            )

        elif event.type == pygame.FINGERUP:

            touches.pop(event.finger_id, None)

        elif event.type == pygame.MOUSEBUTTONDOWN:

            mouse_down = True
            mouse_pos = event.pos

            if game_state == "menu" and start_btn.collidepoint(mouse_pos):
                start_game = True
            elif game_state == "menu" and levels_btn.collidepoint(mouse_pos):
                game_state = "level_select"
                mouse_down = False
            elif game_state == "level_select":
                if back_btn.collidepoint(mouse_pos):
                    game_state = "menu"
                    mouse_down = False
                else:
                    for idx, rect in enumerate(level_select_buttons, start=1):
                        if rect.collidepoint(mouse_pos) and idx <= unlocked_level:
                            requested_level = idx
                            start_game = True
                            game_state = "menu"
                            break
            elif game_state == "menu" and shop_btn.collidepoint(mouse_pos):
                game_state = "shop"; mouse_down = False
            elif game_state == "menu" and missions_btn.collidepoint(mouse_pos):
                game_state = "missions"; mouse_down = False
            elif game_state == "shop":
                if back_btn.collidepoint(mouse_pos): game_state = "menu"; mouse_down = False
                else:
                    for i, rect in enumerate(shop_cards):
                        if rect.collidepoint(mouse_pos):
                            if i in owned_skins: selected_skin = i
                            elif diamonds >= SKINS[i]["cost"]:
                                diamonds -= SKINS[i]["cost"]
                                owned_skins.append(i); selected_skin = i; save_progress()
            elif game_state == "missions":
                if back_btn.collidepoint(mouse_pos): game_state = "menu"; mouse_down = False
                elif mission_claim_btn.collidepoint(mouse_pos) and not mission_claimed and mission_gems >= 5 and mission_kills >= 3:
                    diamonds += 15; mission_claimed = True; save_progress()
            elif game_state == "menu" and settings_btn.collidepoint(mouse_pos):
                game_state = "settings"
                mouse_down = False
            elif game_state == "settings" and back_btn.collidepoint(mouse_pos):
                game_state = "menu"
                mouse_down = False
            elif game_state == "playing" and pause_btn.collidepoint(mouse_pos):
                game_state = "paused"
                mouse_down = False
            elif game_state == "paused":
                if resume_btn.collidepoint(mouse_pos):
                    game_state = "playing"
                elif menu_btn.collidepoint(mouse_pos):
                    game_state = "menu"

            restart_touch = True

        elif event.type == pygame.MOUSEBUTTONUP:

            mouse_down = False
            mouse_pos = event.pos

        elif event.type == pygame.MOUSEMOTION:

            mouse_pos = event.pos

    # VERIFICATION DIMENSIONS
    if screen.get_size() != (W, H):
        update_screen_dimensions()

    # =====================================
    # MENU
    # =====================================

    if game_state == "menu":

        if start_game:

            restart(requested_level or selected_level)
            game_state = "playing"
            touches.clear()
            mouse_down = False

        else:

            draw_menu()

    # =====================================
    # JEU
    # =====================================

    elif game_state == "paused":
        draw_pause()

    elif game_state == "settings":
        draw_settings()

    elif game_state == "shop":
        draw_shop()

    elif game_state == "missions":
        draw_missions()

    elif game_state == "level_select":
        draw_level_select()

    elif game_state == "playing":

        keys = pygame.key.get_pressed()

        if keys[pygame.K_LEFT]:
            move_left = True

        if keys[pygame.K_RIGHT]:
            move_right = True

        if keys[pygame.K_SPACE]:
            do_jump = True

        if keys[pygame.K_x]:
            do_attack = True
        if keys[pygame.K_c]:
            do_power = True

        all_touches = list(touches.values())

        if mouse_down:
            all_touches.append(mouse_pos)

        for pos in all_touches:

            if left_btn.collidepoint(pos):
                move_left = True

            if right_btn.collidepoint(pos):
                move_right = True

            if jump_btn.collidepoint(pos):
                do_jump = True

            if attack_btn.collidepoint(pos):
                do_attack = True
            if power_btn.collidepoint(pos):
                do_power = True

        # DEPLACEMENT
        vx = 0

        if move_left:
            vx = -speed

        if move_right:
            vx = speed

        if vx > 0:
            facing = 1
        elif vx < 0:
            facing = -1

        player.x += vx

        player.left = max(0, player.left)
        player.right = min(world_width, player.right)

        # GRAVITE
        old_bottom = player.bottom

        vy += gravity
        player.y += vy

        on_ground = False

        over_pit = any(
            x <= player.centerx <= x+width
            for x, width in pits
        )

        if player.bottom >= ground_y and not over_pit and vy >= 0:

            player.bottom = ground_y
            vy = 0
            on_ground = True

        # PLATEFORMES
        for p in platforms:

            if player.colliderect(p) and old_bottom <= p.top+10 and vy >= 0:

                player.bottom = p.top
                vy = 0
                on_ground = True

        # SAUT
        if do_jump and on_ground:

            play_sound("jump")
            vy = jump_power
            on_ground = False

        # COMBAT ET POUVOIR SPECIAL
        now = pygame.time.get_ticks()
        if do_power and now >= power_ready_at:
            power_ready_at = now + power_cooldown
            power_effect_until = now + 420
            play_sound("attack")
            for enemy in enemies[:]:
                if abs(enemy["rect"].centerx-player.centerx) <= 190:
                    enemies.remove(enemy); score += 50; mission_kills += 1
            if boss["alive"] and abs(boss["rect"].centerx-player.centerx) <= 220:
                boss["hp"] = max(0, boss["hp"]-2)
                if boss["hp"] == 0:
                    boss["alive"] = False; score += 500; diamonds += 5; save_progress()

        if do_attack and now >= next_attack:

            play_sound("attack")
            attack_until = now+attack_duration
            next_attack = now+attack_cooldown

        if now < attack_until:

            if facing == 1:
                sword_hitbox = pygame.Rect(player.right, player.y+8, 55, 35)
            else:
                sword_hitbox = pygame.Rect(player.left-55, player.y+8, 55, 35)

            for enemy in enemies[:]:

                if sword_hitbox.colliderect(enemy["rect"]):

                    enemies.remove(enemy)
                    play_sound("hit")
                    score += 50
                    mission_kills += 1
            if boss["alive"] and sword_hitbox.colliderect(boss["rect"]):
                boss["hp"] = max(0, boss["hp"]-1)
                if boss["hp"] == 0:
                    boss["alive"] = False; score += 500; diamonds += 5; save_progress()

        # MONSTRES
        for enemy in enemies:

            r = enemy["rect"]
            r.x += enemy["speed"]*enemy["direction"]

            if r.x <= enemy["min"]:
                enemy["direction"] = 1

            if r.x >= enemy["max"]:
                enemy["direction"] = -1

        # DANGERS
        if now > invulnerable_until:

            dangerous = False

            for spike in spikes:
                if player.colliderect(spike):
                    dangerous = True

            for enemy in enemies:
                if player.colliderect(enemy["rect"]):
                    dangerous = True
            if boss["alive"] and player.colliderect(boss["rect"]):
                dangerous = True

            if player.y > H+100:
                dangerous = True

            if dangerous:
                lose_life()

        # BOSS FINAL
        if boss["alive"]:
            br = pygame.Rect(boss["rect"].x-camera, boss["rect"].y, boss["rect"].width, boss["rect"].height)
            pygame.draw.ellipse(screen, (65, 25, 95), (br.x-5, br.y+br.height-12, br.width+10, 16))
            pygame.draw.rect(screen, (105, 35, 145), br, border_radius=18)
            pygame.draw.circle(screen, (255, 90, 70), (br.x+24, br.y+30), 9)
            pygame.draw.circle(screen, (255, 90, 70), (br.x+58, br.y+30), 9)
            pygame.draw.line(screen, (40, 15, 55), (br.x+18, br.y+58), (br.x+64, br.y+58), 5)
            bar = pygame.Rect(br.x-4, br.y-18, br.width+8, 9)
            pygame.draw.rect(screen, (55, 25, 35), bar, border_radius=4)
            pygame.draw.rect(screen, (255, 65, 65), (bar.x, bar.y, int(bar.width*boss["hp"]/boss["max_hp"]), bar.height), border_radius=4)
            boss_label = font.render("BOSS FINAL", True, WHITE)
            screen.blit(boss_label, (br.centerx-boss_label.get_width()//2, br.y-45))
        if now < power_effect_until:
            pygame.draw.circle(screen, (80, 220, 255), (int(player.centerx-camera), player.centery), 95, 5)

        # PIECES
        for coin in coins[:]:

            if player.colliderect(coin):

                coins.remove(coin)
                play_sound("coin")
                score += 10

        # DIAMANTS : monnaie persistante pour la boutique
        for gem in diamonds_world[:]:
            if player.colliderect(gem):
                diamonds_world.remove(gem)
                diamonds += 1
                mission_gems += 1
                play_sound("coin")
                save_progress()

        # 5 NIVEAUX : chaque tranche de 900 pixels est un niveau
        new_level = min(5, int(player.x / 900) + 1)
        if new_level != level:
            level = new_level
            level_notice_until = pygame.time.get_ticks() + 1800
            unlocked_level = max(unlocked_level, min(5, level+1))
            save_progress()
            play_sound("level")
            score += 25

        if player.x >= world_width - 100 and not victory and not boss["alive"]:
            victory = True
            play_sound("victory")
            unlocked_level = 5
            save_progress()

        # CAMERA
        camera = max(0, player.x-W//3)

        # DESSIN
        draw_background()

        start = 0

        for x, width in sorted(pits):

            if x > start:

                pygame.draw.rect(
                    screen, GREEN,
                    (int(start-camera), ground_y, x-start, H-ground_y)
                )

            pygame.draw.rect(
                screen, ORANGE,
                (int(x-camera), ground_y+5, width, H-ground_y)
            )

            start = x+width

        pygame.draw.rect(
            screen, GREEN,
            (int(start-camera), ground_y, world_width-start, H-ground_y)
        )

        # PLATEFORMES
        for p in platforms:

            r = pygame.Rect(p.x-camera, p.y, p.width, p.height)

            pygame.draw.rect(screen, BROWN, r, border_radius=8)
            pygame.draw.rect(screen, GREEN, (r.x, r.y, r.width, 7), border_radius=5)

        # PICS
        for spike in spikes:

            x = int(spike.x-camera)

            pygame.draw.polygon(
                screen, RED,
                [
                    (x, ground_y),
                    (x+spike.width//2, ground_y-30),
                    (x+spike.width, ground_y)
                ]
            )

        # MONSTRES
        for enemy in enemies:

            r = enemy["rect"]
            x = int(r.x-camera)

            # Monstre vivant : petit rebond et antennes animees.
            bounce = int(math.sin(now * 0.012 + r.x * 0.03) * 3)
            body_y = r.y + bounce
            pygame.draw.ellipse(screen, (70, 35, 105), (x+3, body_y+5, r.width-6, r.height-3))
            pygame.draw.ellipse(screen, PURPLE, (x, body_y, r.width, r.height-5))
            pygame.draw.line(screen, (95, 35, 135), (x+12, body_y+5), (x+8, body_y-3), 3)
            pygame.draw.line(screen, (95, 35, 135), (x+30, body_y+5), (x+34, body_y-3), 3)
            pygame.draw.circle(screen, WHITE, (x+13, body_y+14), 7)
            pygame.draw.circle(screen, WHITE, (x+29, body_y+14), 7)
            pygame.draw.circle(screen, BLACK, (x+13, body_y+14), 3)
            pygame.draw.circle(screen, BLACK, (x+29, body_y+14), 3)

        # PIECES
        for coin in coins:

            x = int(coin.x-camera)

            # Piece qui tourne sur elle-meme avec un reflet anime.
            spin = 0.25 + abs(math.sin(now * 0.009 + coin.x)) * 0.75
            coin_w = max(4, int(20 * spin))
            coin_rect = pygame.Rect(x+11-coin_w//2, coin.y+1, coin_w, 20)
            pygame.draw.ellipse(screen, (180, 125, 15), coin_rect.inflate(3, 3))
            pygame.draw.ellipse(screen, YELLOW, coin_rect)
            if spin > 0.55:
                pygame.draw.line(screen, (255, 245, 150), (coin_rect.centerx, coin.y+5), (coin_rect.centerx, coin.y+17), 2)

        # DIAMANTS COLLECTIBLES
        for gem in diamonds_world:
            gx = int(gem.centerx-camera)
            gy = gem.centery + int(math.sin(now*0.006+gem.x)*4)
            pygame.draw.polygon(screen, (30, 190, 255), [(gx, gy-14), (gx+11, gy), (gx, gy+14), (gx-11, gy)])
            pygame.draw.polygon(screen, (175, 240, 255), [(gx, gy-9), (gx+5, gy), (gx, gy+7), (gx-5, gy)])

        # PERSONNAGE
        px = int(player.x-camera)
        draw_player(px, now)

        # HUD modernisé
        hud = pygame.Surface((245, 126), pygame.SRCALPHA)
        pygame.draw.rect(hud, (255, 255, 255, 205), (0, 0, 245, 126), border_radius=18)
        pygame.draw.rect(hud, (35, 85, 145, 220), (0, 0, 245, 126), 3, border_radius=18)
        screen.blit(hud, (14, 12))
        screen.blit(font.render("SCORE : "+str(score), True, (20, 45, 80)), (28, 23))
        screen.blit(font.render("VIES : "+str(lives), True, (205, 45, 55)), (28, 59))
        screen.blit(font.render("NIVEAU : "+str(level)+"/5", True, (20, 95, 65)), (28, 95))

        if pygame.time.get_ticks() < level_notice_until:
            notice = big_font.render("NIVEAU "+str(level), True, YELLOW)
            screen.blit(notice, (W//2-notice.get_width()//2, 35))

        draw_buttons()
        cooldown_left = max(0, power_ready_at-pygame.time.get_ticks())
        if cooldown_left:
            cd = font.render(str((cooldown_left+999)//1000)+"s", True, WHITE)
            screen.blit(cd, (power_btn.centerx-cd.get_width()//2, power_btn.y-28))
        pygame.draw.rect(screen, DARK, pause_btn, border_radius=12)
        pause_label = font.render("II", True, WHITE)
        screen.blit(pause_label, (pause_btn.centerx-pause_label.get_width()//2, pause_btn.centery-pause_label.get_height()//2))
        best_label = font.render("RECORD: "+str(best_score), True, WHITE)
        screen.blit(best_label, (W-230, 75))

        if victory:
            screen.fill(DARK)
            win_text = big_font.render("BRAVO ! VICTOIRE !", True, YELLOW)
            score_text = font.render("SCORE FINAL : "+str(score), True, WHITE)
            retry_text = font.render("TOUCHE POUR REVENIR AU MENU", True, WHITE)
            screen.blit(win_text, (W//2-win_text.get_width()//2, H//2-70))
            screen.blit(score_text, (W//2-score_text.get_width()//2, H//2))
            screen.blit(retry_text, (W//2-retry_text.get_width()//2, H//2+55))
            if restart_touch or keys[pygame.K_RETURN]:
                game_state = "menu"
                victory = False
                touches.clear()
                mouse_down = False

        # GAME OVER
        if game_over:

            save_progress()
            screen.fill((30, 40, 75))

            title = big_font.render("GAME OVER", True, WHITE)
            retry = font.render("TOUCHE POUR RECOMMENCER", True, YELLOW)

            screen.blit(title, (W//2-title.get_width()//2, H//2-40))
            screen.blit(retry, (W//2-retry.get_width()//2, H//2+30))

            if restart_touch or keys[pygame.K_RETURN]:
                restart()
                touches.clear()

    pygame.display.flip()

save_progress()
pygame.quit()
sys.exit()
