import pygame
import sys
import json
import os
import random
import time
import wave
import struct
import math

pygame.init()
pygame.mixer.init()

WIDTH = 400
HEIGHT = 600
# Utilize SCALED and FULLSCREEN flags to blow the native 400x600 aspect ratio up to the user's monitor size automatically natively
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN | pygame.SCALED)
pygame.display.set_caption("Traffic Racing Game")

clock = pygame.time.Clock()
FPS = 60 # Hard FPS Limit initialized to guarantee processing isn't wasted

# --- Procedural Sound Generation (Zero Dependencies) ---
def generate_placeholder_sounds():
    """Generates basic procedural audio files if they don't exist yet!"""
    def make_sound(name, duration, func):
        if os.path.exists(name): return
        with wave.open(name, 'w') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(44100)
            for i in range(int(44100 * duration)):
                t = i / 44100.0
                val = max(-1.0, min(1.0, func(t)))
                w.writeframesraw(struct.pack('<h', int(val * 32767)))

    make_sound('click.wav', 0.1, lambda t: math.sin(2 * math.pi * 800 * t) * math.exp(-t * 30))
    make_sound('engine.wav', 0.5, lambda t: (math.sin(2 * math.pi * 55 * t) + math.sin(2 * math.pi * 56 * t)) * 0.4)
    make_sound('crash.wav', 0.8, lambda t: random.uniform(-1, 1) * math.exp(-t * 5))

generate_placeholder_sounds()

class DummySound:
    def play(self, *args, **kwargs): pass
    def stop(self): pass

try:
    snd_click = pygame.mixer.Sound('click.wav')
    snd_engine = pygame.mixer.Sound('engine.wav')
    snd_crash = pygame.mixer.Sound('crash.wav')
    
    snd_click.set_volume(0.8)
    snd_engine.set_volume(0.2)
    snd_crash.set_volume(0.9)
except Exception:
    snd_click = snd_engine = snd_crash = DummySound()

# --- Database Setup (JSON) ---
DB_FILE = 'users.json'

def load_users():
    if not os.path.exists(DB_FILE): return {}
    try:
        with open(DB_FILE, 'r') as f:
            data = json.load(f)
            for k, v in data.items():
                if isinstance(v, str): data[k] = {"password": v, "car": 0, "highscore": 0}
                elif "highscore" not in v: v["highscore"] = 0
            return data
    except Exception:
        return {}

def save_users(users):
    with open(DB_FILE, 'w') as f: json.dump(users, f)

def register_user(username, password):
    if not username or not password: return False, "Fields cannot be empty!"
    users = load_users()
    if username in users: return False, "User already exists!"
    users[username] = {"password": password, "car": 0, "highscore": 0}
    save_users(users)
    return True, "Registration successful!"

def login_user(username, password):
    if not username or not password: return False, "Fields cannot be empty!"
    users = load_users()
    user_data = users.get(username)
    if user_data and user_data.get("password") == password: return True, "Login successful!"
    return False, "Invalid credentials!"

def update_user_car(username, car_index):
    users = load_users()
    if username in users:
        users[username]["car"] = car_index
        save_users(users)

def get_user_car(username):
    users = load_users()
    if username in users: return users[username].get("car", 0)
    return 0

def update_user_highscore(username, score):
    users = load_users()
    if username in users:
        current_best = users[username].get("highscore", 0)
        if score > current_best:
            users[username]["highscore"] = int(score)
            save_users(users)

def get_user_highscore(username):
    users = load_users()
    if username in users: return users[username].get("highscore", 0)
    return 0

# --- Colors & Fonts ---
DARK_GREY = (30, 30, 30); LIGHT_GREY = (100, 100, 100); WHITE = (255, 255, 255)
NEON_BLUE = (0, 212, 255); NEON_BLUE_HOVER = (50, 230, 255); NEON_RED = (255, 80, 80)
NEON_GREEN = (80, 255, 80); BLACK = (0, 0, 0); ROAD_GREY = (50, 50, 50)

TITLE_FONT = pygame.font.SysFont("impact", 48)
HEADER_FONT = pygame.font.SysFont("impact", 36)
LABEL_FONT = pygame.font.SysFont("arial", 18, bold=True)
TEXT_FONT = pygame.font.SysFont("arial", 22)
BUTTON_FONT = pygame.font.SysFont("arial", 22, bold=True)
SMALL_FNT = pygame.font.SysFont("arial", 14, bold=True)
HUD_FNT = pygame.font.SysFont("arial", 16, bold=True)
STAT_FONT = pygame.font.SysFont("arial", 18, bold=True)
VAL_FONT = pygame.font.SysFont("arial", 20, bold=True)

# --- Asset Paths ---
BG_IMAGE_PATH = r"C:\Users\NISHANTH KUMAR R\.gemini\antigravity\brain\4ee46d91-146a-4bee-a535-6e38fd2ff284\racing_bg_1776953539117.png"
CAR_PATHS = [
    r"C:\Users\NISHANTH KUMAR R\.gemini\antigravity\brain\4ee46d91-146a-4bee-a535-6e38fd2ff284\car_red_1776953830057.png",
    r"C:\Users\NISHANTH KUMAR R\.gemini\antigravity\brain\4ee46d91-146a-4bee-a535-6e38fd2ff284\car_blue_1776953849119.png",
    r"C:\Users\NISHANTH KUMAR R\.gemini\antigravity\brain\4ee46d91-146a-4bee-a535-6e38fd2ff284\car_green_1776953865583.png"
]

def load_and_scale(path, size):
    try:
        img = pygame.image.load(path)
        # PERFORMANCE OPTIMIZATION: convert_alpha natively loads graphics rapidly into GPU VRAM matching the surface format.
        img = img.convert_alpha() 
        return pygame.transform.scale(img, size)
    except Exception:
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill(NEON_BLUE)
        pygame.draw.rect(surf, WHITE, surf.get_rect(), 2)
        return surf

# MEMORY OPTIMIZATION: Load Graphics Exactly Once
bg_image = load_and_scale(BG_IMAGE_PATH, (WIDTH, HEIGHT))
menu_car_images = [load_and_scale(p, (80, 140)) for p in CAR_PATHS]
# PERFORMANCE OPTIMIZATION: Shrink hitbox payload sprites aggressively once for the whole system
game_car_images = [load_and_scale(p, (50, 100)) for p in CAR_PATHS]
enemy_car_images = [pygame.transform.rotate(img, 180) for img in game_car_images]

# MEMORY OPTIMIZATION: Cache static UI transparent backgrounds instead of continuously generating Surface objects at 60fps
hud_static_bg = pygame.Surface((WIDTH, 70), pygame.SRCALPHA)
hud_static_bg.fill((0, 0, 0, 180))

cached_overlays = {}
def draw_overlay(screen, alpha=160):
    """Draws screen darken effect efficiently by caching layers in memory to prevent GC spikes!"""
    if alpha not in cached_overlays:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, alpha))
        cached_overlays[alpha] = overlay
    screen.blit(cached_overlays[alpha], (0, 0))

def draw_title(screen, text, y_pos, font=TITLE_FONT, color=WHITE, shadow=NEON_BLUE):
    title_surf = font.render(text, True, color)
    shadow_surf = font.render(text, True, shadow)
    title_rect = title_surf.get_rect(center=(WIDTH//2, y_pos))
    screen.blit(shadow_surf, (title_rect.x + 3, title_rect.y + 3))
    screen.blit(title_surf, title_rect)

# --- UI Components ---
class InputBox:
    def __init__(self, x, y, w, h, label, is_password=False):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = LIGHT_GREY
        self.text = ''
        self.label = label
        self.txt_surface = TEXT_FONT.render(self.text, True, WHITE)
        self.active = False
        self.is_password = is_password
        self.cursor_visible = True
        self.cursor_timer = 0
        
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            self.color = NEON_BLUE if self.active else LIGHT_GREY
            if self.active: snd_click.play()
            
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE: self.text = self.text[:-1]
            elif event.key != pygame.K_RETURN and len(self.text) < 15: self.text += event.unicode
            disp = '*' * len(self.text) if self.is_password else self.text
            self.txt_surface = TEXT_FONT.render(disp, True, WHITE)

    def update(self, dt):
        if self.active:
            self.cursor_timer += dt
            if self.cursor_timer >= 500:
                self.cursor_visible = not self.cursor_visible
                self.cursor_timer = 0
        else:
            self.cursor_visible = False

    def draw(self, screen):
        screen.blit(LABEL_FONT.render(self.label, True, (200, 200, 200)), (self.rect.x, self.rect.y - 25))
        pygame.draw.rect(screen, (40, 40, 40), self.rect, border_radius=4)
        screen.blit(self.txt_surface, (self.rect.x + 10, self.rect.y + 10))
        if self.cursor_visible:
            cx = self.rect.x + 10 + self.txt_surface.get_width() + 2
            pygame.draw.line(screen, NEON_BLUE, (cx, self.rect.y + 8), (cx, self.rect.y + self.rect.h - 8), 2)
        pygame.draw.rect(screen, self.color, self.rect, 2, border_radius=4)
        
    def reset(self):
        self.text = ''
        self.txt_surface = TEXT_FONT.render('', True, WHITE)

class Button:
    def __init__(self, x, y, w, h, text, font=BUTTON_FONT, bg_color=NEON_BLUE, hover_color=NEON_BLUE_HOVER):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.font = font
        self.base_color = bg_color
        self.hover_color = hover_color
        self.hover = False
        
    def draw(self, screen):
        self.hover = self.rect.collidepoint(pygame.mouse.get_pos())
        color = self.hover_color if self.hover else self.base_color
        pygame.draw.rect(screen, color, self.rect, border_radius=5)
        text_surf = self.font.render(self.text, True, BLACK)
        screen.blit(text_surf, text_surf.get_rect(center=self.rect.center))
        
    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hover:
            snd_click.play()
            return True
        return False

class CarSelectButton:
    def __init__(self, x, y, image, index):
        self.rect = pygame.Rect(x, y, image.get_width(), image.get_height())
        self.image = image
        self.index = index
        self.hover = False
        
    def draw(self, screen, selected_index):
        pygame.draw.rect(screen, DARK_GREY, self.rect, border_radius=8)
        screen.blit(self.image, self.rect)
        self.hover = self.rect.collidepoint(pygame.mouse.get_pos())
        if self.index == selected_index: pygame.draw.rect(screen, NEON_GREEN, self.rect, 4, border_radius=8)
        elif self.hover: pygame.draw.rect(screen, NEON_BLUE_HOVER, self.rect, 2, border_radius=8)
            
    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hover:
            snd_click.play()
            return True
        return False

def main():
    padding_x = 50
    input_w = WIDTH - (padding_x * 2)
    
    # Auth UI
    driver_input = InputBox(padding_x, 220, input_w, 45, "Driver ID")
    access_input = InputBox(padding_x, 310, input_w, 45, "Access Code", is_password=True)
    auth_inputs = [driver_input, access_input]
    action_btn = Button(padding_x, 400, input_w, 50, "LOGIN")
    switch_btn = Button(padding_x, 470, input_w, 35, "Create Account", font=SMALL_FNT, bg_color=LIGHT_GREY, hover_color=WHITE)
    
    # Main Menu UI
    mm_btn_w = 250; mm_btn_x = (WIDTH - mm_btn_w) // 2
    btn_start = Button(mm_btn_x, 200, mm_btn_w, 50, "START RACE", bg_color=NEON_GREEN, hover_color=(120, 255, 120))
    btn_cars = Button(mm_btn_x, 270, mm_btn_w, 50, "GARAGE (CHOOSE CAR)")
    btn_score = Button(mm_btn_x, 340, mm_btn_w, 50, "HIGH SCORES")
    btn_logout = Button(mm_btn_x, 410, mm_btn_w, 50, "LOGOUT", bg_color=NEON_RED, hover_color=(255, 120, 120))
    
    # Garage UI
    car_btns = []
    start_x = 30
    spacing = 110
    for i, img in enumerate(menu_car_images): car_btns.append(CarSelectButton(start_x + (i * spacing), 250, img, i))
    btn_back_car = Button(padding_x, 480, input_w, 50, "BACK TO MENU")
    
    # Game Over Analytics UI Buttons
    btn_restart = Button(mm_btn_x, 440, mm_btn_w, 45, "RESTART RACE", bg_color=NEON_GREEN, hover_color=(120, 255, 120))
    btn_go_menu = Button(mm_btn_x, 500, mm_btn_w, 45, "MAIN MENU")
    
    # Global Session State
    screen_state = "LOGIN"
    current_user = ""
    selected_car_index = 0
    message_text = ""
    message_color = WHITE
    message_timer = 0
    
    # Optimisation: Cache JSON payload for leaderboard temporarily so we don't spam disk!
    cached_leaderboard = []
    
    # Internal Game State
    player_x = 0; player_y = 0; player_speed = 350; player_w = 50; player_h = 100
    road_offset_y = 0; road_speed = 600; dash_spacing = 80
    enemies = []; enemy_spawn_timer = 0
    score = 0; best_score = 0; time_survived = 0.0; cars_dodged = 0
    level_mult = 1.0; fail_streak_offset = 0.0
    is_paused = False

    running = True
    while running:
        dt = clock.tick(FPS) # ENFORCED HARDWARE FRAME CAPPING
        
        # 1. Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                if screen_state in ["LOGIN", "SIGNUP", "MAIN_MENU"]:
                    running = False
                elif screen_state == "GAME":
                    update_user_highscore(current_user, score)
                    snd_engine.stop()
                    screen_state = "MAIN_MENU"
                else:
                    screen_state = "MAIN_MENU"
                continue
                
            if screen_state in ["LOGIN", "SIGNUP"]:
                for box in auth_inputs: box.handle_event(event)
                
                if action_btn.is_clicked(event):
                    user_id = driver_input.text
                    code = access_input.text
                    if screen_state == "LOGIN":
                        success, msg = login_user(user_id, code)
                        if success:
                            current_user = user_id
                            selected_car_index = get_user_car(user_id)
                            screen_state = "MAIN_MENU"
                            fail_streak_offset = 0.0
                            for box in auth_inputs: box.reset()
                        else:
                            message_text, message_color, message_timer = msg, NEON_RED, 3000
                    elif screen_state == "SIGNUP":
                        success, msg = register_user(user_id, code)
                        if success:
                            message_text, message_color, message_timer = msg, NEON_GREEN, 3000
                            screen_state, action_btn.text, switch_btn.text = "LOGIN", "LOGIN", "Create Account"
                        else:
                            message_text, message_color, message_timer = msg, NEON_RED, 3000

                if switch_btn.is_clicked(event):
                    message_text = ""
                    for box in auth_inputs: box.reset()
                    if screen_state == "LOGIN":
                        screen_state, action_btn.text, switch_btn.text = "SIGNUP", "REGISTER", "Back to Login"
                    else:
                        screen_state, action_btn.text, switch_btn.text = "LOGIN", "LOGIN", "Create Account"

            elif screen_state == "MAIN_MENU":
                if btn_start.is_clicked(event):
                    player_x, player_y = (WIDTH - player_w) // 2, HEIGHT - player_h - 20
                    road_offset_y = 0; enemies = []; enemy_spawn_timer = 1000
                    score = 0; time_survived = 0.0; cars_dodged = 0
                    is_paused = False
                    screen_state = "GAME"
                    snd_engine.play(loops=-1)
                    
                if btn_cars.is_clicked(event): screen_state = "CHOOSE_CAR"
                
                if btn_score.is_clicked(event): 
                    # I/O OPTIMIZATION: Parse and sort JSON once upon explicit click, avoiding spam calls
                    all_users = load_users()
                    cached_leaderboard = sorted([(k, v.get('highscore', 0)) for k, v in all_users.items()], key=lambda x: x[1], reverse=True)
                    screen_state = "HIGH_SCORE"
                    
                if btn_logout.is_clicked(event):
                    current_user = ""
                    screen_state = "LOGIN"

            elif screen_state == "CHOOSE_CAR":
                for cb in car_btns:
                    if cb.is_clicked(event):
                        selected_car_index = cb.index
                        update_user_car(current_user, selected_car_index)
                if btn_back_car.is_clicked(event): screen_state = "MAIN_MENU"
                    
            elif screen_state == "GAME_OVER":
                if btn_restart.is_clicked(event):
                    player_x, player_y = (WIDTH - player_w) // 2, HEIGHT - player_h - 20
                    road_offset_y = 0; enemies = []; enemy_spawn_timer = 1000
                    score = 0; time_survived = 0.0; cars_dodged = 0
                    is_paused = False
                    screen_state = "GAME"
                    snd_engine.play(loops=-1)
                if btn_go_menu.is_clicked(event): screen_state = "MAIN_MENU"

            elif screen_state == "GAME":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p:
                        is_paused = not is_paused
                        if is_paused: snd_engine.stop()
                        else: snd_engine.play(loops=-1)

        # 2. Logic & Mechanics
        if screen_state in ["LOGIN", "SIGNUP"]:
            for box in auth_inputs: box.update(dt)
            if message_timer > 0:
                message_timer -= dt
                if message_timer <= 0: message_text = ""
                
        elif screen_state == "GAME":
            if not is_paused:
                keys = pygame.key.get_pressed()
                move_delta = player_speed * (dt / 1000.0)
                
                if keys[pygame.K_LEFT]: player_x -= move_delta
                if keys[pygame.K_RIGHT]: player_x += move_delta
                    
                if player_x < 20: player_x = 20
                elif player_x > WIDTH - player_w - 20: player_x = WIDTH - player_w - 20
                
                time_survived += dt / 1000.0
                level_mult = max(0.4, 1.0 + fail_streak_offset + (score / 350.0))
                
                road_offset_y += (road_speed * level_mult) * (dt / 1000.0)
                if road_offset_y >= dash_spacing: road_offset_y -= dash_spacing
                    
                score += 10 * (dt / 1000.0)
                    
                enemy_spawn_timer -= dt
                if enemy_spawn_timer <= 0:
                    enemy_spawn_timer = max(300, random.randint(800, 2200) / level_mult)
                    ex = random.randint(20, WIDTH - player_w - 20)
                    espeed = random.randint(400, 700) * level_mult
                    enemies.append({'x': ex, 'y': -player_h, 'img': random.choice(enemy_car_images), 'speed': espeed})
                    
                # CPU OPTIMIZATION: List Comprehension avoiding in-place array deletion overheads for 60fps tracking
                alive_enemies = []
                for e in enemies:
                    e['y'] += e['speed'] * (dt / 1000.0)
                    if e['y'] <= HEIGHT: alive_enemies.append(e)
                    else: cars_dodged += 1 
                enemies = alive_enemies
                
                # --- Collision Detection Physics ---
                player_rect = pygame.Rect(player_x, player_y, player_w, player_h).inflate(-15, -15)
                for e in enemies:
                    enemy_rect = pygame.Rect(e['x'], e['y'], player_w, player_h).inflate(-15, -15)
                    if player_rect.colliderect(enemy_rect):
                        screen_state = "GAME_OVER"
                        
                        snd_engine.stop()
                        snd_crash.play()
                        
                        best_score = get_user_highscore(current_user)
                        if score > best_score:
                            update_user_highscore(current_user, score)
                            best_score = score
                            
                        if score < 50: fail_streak_offset -= 0.15
                        else: fail_streak_offset = 0.0
                        break
        
        # 3. Content Rendering
        screen.fill(BLACK)
        
        if screen_state in ["LOGIN", "SIGNUP", "MAIN_MENU", "CHOOSE_CAR", "HIGH_SCORE"]: screen.blit(bg_image, (0, 0))
            
        if screen_state in ["LOGIN", "SIGNUP"]:
            draw_overlay(screen, 160)
            draw_title(screen, "TRAFFIC RACER", 100)
            sub_text = "LOGIN" if screen_state == "LOGIN" else "REGISTRATION"
            screen.blit(LABEL_FONT.render(sub_text, True, NEON_BLUE), (WIDTH//2 - 25, 150))
            for box in auth_inputs: box.draw(screen)
            action_btn.draw(screen)
            switch_btn.draw(screen)
            if message_text:
                msg_surf = SMALL_FNT.render(message_text, True, message_color)
                screen.blit(msg_surf, msg_surf.get_rect(center=(WIDTH//2, 380)))

        elif screen_state == "MAIN_MENU":
            draw_overlay(screen, 190)
            draw_title(screen, "MAIN MENU", 80)
            welcome_txt = TEXT_FONT.render(f"Driver: {current_user}", True, WHITE)
            screen.blit(welcome_txt, welcome_txt.get_rect(center=(WIDTH//2, 140)))
            
            btn_start.draw(screen)
            btn_cars.draw(screen)
            btn_score.draw(screen)
            btn_logout.draw(screen)

        elif screen_state == "CHOOSE_CAR":
            draw_overlay(screen, 200)
            draw_title(screen, "GARAGE", 80, font=HEADER_FONT)
            info_txt = TEXT_FONT.render("Select your vehicle for the race:", True, WHITE)
            screen.blit(info_txt, info_txt.get_rect(center=(WIDTH//2, 160)))
            for cb in car_btns: cb.draw(screen, selected_car_index)
            btn_back_car.draw(screen)

        elif screen_state == "HIGH_SCORE":
            draw_overlay(screen, 220)
            draw_title(screen, "LEADERBOARD", 80, font=HEADER_FONT)
            
            y_off = 150
            # Pull from cached variable inherently speeding up framerate loading time loops
            for rank, (uname, bscore) in enumerate(cached_leaderboard[:6]):
                color = NEON_GREEN if uname == current_user else WHITE
                txt = TEXT_FONT.render(f"[{rank+1}]  {uname} : {int(bscore)}", True, color)
                screen.blit(txt, txt.get_rect(center=(WIDTH//2, y_off)))
                y_off += 45
            esc_txt = SMALL_FNT.render("Press ESC to go back", True, NEON_BLUE)
            screen.blit(esc_txt, esc_txt.get_rect(center=(WIDTH//2, HEIGHT - 30)))

        elif screen_state in ["GAME", "GAME_OVER"]:
            screen.fill(ROAD_GREY)
            for y_line in range(-dash_spacing, HEIGHT, dash_spacing):
                pygame.draw.rect(screen, WHITE, (WIDTH // 2 - 5, y_line + road_offset_y, 10, 40))
                
            pygame.draw.rect(screen, NEON_BLUE, (0, 0, 15, HEIGHT))
            pygame.draw.rect(screen, NEON_BLUE, (WIDTH - 15, 0, 15, HEIGHT))
            
            for e in enemies: screen.blit(e['img'], (e['x'], e['y']))
            screen.blit(game_car_images[selected_car_index], (player_x, player_y))
            
            # --- HUD Rendering ---
            if screen_state == "GAME":
                # Blits purely cached global HUD backdrop
                screen.blit(hud_static_bg, (0, 0))
                
                driver_txt = HUD_FNT.render(f"ID: {current_user}", True, WHITE)
                time_txt   = HUD_FNT.render(f"TIME: {time_survived:.1f}s", True, WHITE)
                speed_txt  = HUD_FNT.render(f"LVL: {level_mult:.2f}x", True, NEON_RED)
                
                screen.blit(driver_txt, (15, 10))
                screen.blit(time_txt,  (WIDTH//2 - time_txt.get_width()//2, 10))
                screen.blit(speed_txt, (WIDTH - speed_txt.get_width() - 15, 10))
                
                score_render = HEADER_FONT.render(f"SCORE: {int(score)}", True, NEON_GREEN)
                screen.blit(score_render, score_render.get_rect(center=(WIDTH//2, 45)))
                
                if is_paused:
                    draw_overlay(screen, 180)
                    draw_title(screen, "PAUSED", HEIGHT // 2 - 20, color=WHITE, shadow=NEON_BLUE)
            
            # --- RACE REPORT ---
            if screen_state == "GAME_OVER":
                draw_overlay(screen, 230)
                draw_title(screen, "RACE REPORT", 60, color=NEON_BLUE)
                
                panel_rect = pygame.Rect(30, 100, WIDTH - 60, 260)
                pygame.draw.rect(screen, (20, 20, 20), panel_rect, border_radius=10)
                pygame.draw.rect(screen, NEON_BLUE, panel_rect, 2, border_radius=10)
                
                accuracy = (cars_dodged / (cars_dodged + 1)) * 100 if (cars_dodged + 1) > 0 else 0
                stat_data = [
                    ("Total Score:", f"{int(score)}", NEON_GREEN),
                    ("Survival Time:", f"{time_survived:.1f}s", WHITE),
                    ("Traffic Dodged:", f"{cars_dodged} Cars", WHITE),
                    ("Evasion Accuracy:", f"{accuracy:.1f}%", WHITE),
                    ("Peak Difficulty:", f"Level {level_mult:.2f}x", NEON_RED)
                ]
                
                sy = 120
                for label, val, val_color in stat_data:
                    screen.blit(STAT_FONT.render(label, True, LIGHT_GREY), (50, sy))
                    val_surf = VAL_FONT.render(val, True, val_color)
                    screen.blit(val_surf, (WIDTH - 50 - val_surf.get_width(), sy - 2))
                    if sy < 300: pygame.draw.line(screen, (40, 40, 40), (50, sy + 30), (WIDTH - 50, sy + 30))
                    sy += 45
                
                best_txt = TEXT_FONT.render(f"PERSONAL BEST SCORE: {int(best_score)}", True, NEON_GREEN)
                screen.blit(best_txt, best_txt.get_rect(center=(WIDTH//2, 390)))
                
                btn_restart.draw(screen)
                btn_go_menu.draw(screen)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
