import os
import random
import re
import sys
import threading
from json import dumps, loads
from time import sleep
from configparser import ConfigParser
from pathlib import Path

from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType, OpenRGBDisconnected, ZoneType
from pynput import keyboard
from pynput.keyboard import Key

if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

CONFIG_PATH = BASE_DIR / 'config.ini'
HIGHSCORE_PATH = BASE_DIR / 'highscore.txt'
BACKUP_PATH = BASE_DIR / 'backup.json'

def load_high_score():
    try:
        return int(HIGHSCORE_PATH.read_text().strip())
    except (OSError, ValueError):
        return 0

def save_high_score(score):
    try:
        HIGHSCORE_PATH.write_text(str(score))
    except OSError as e:
        print(f"Couldn't save high score: {e}")
    
DEFAULT_CONFIG = {
    'game': {
        'start_length': '3',
        'start_x': '0',
        'start_y': '0',
        'invincible': 'false',
        'speed_multiplier': '1',
        'start_interval': '0.25',
        'end_interval': '0.15',
    },
    'keyboard': {
        'name': '',
        'keyboard_suppression': 'false',
    },
    'colors': {
        'off': '0, 0, 0',
        'apple': '255, 0, 0',
        'controls': '255, 255, 255',
        'pause': '255, 0, 0',
        'death': '255, 0, 0',
    },
}

config = ConfigParser()
config.read_dict(DEFAULT_CONFIG)
config.read(CONFIG_PATH)

try:
    with open(CONFIG_PATH, 'w') as f:
        config.write(f)
except OSError as e:
    print(f"Couldn't save {CONFIG_PATH}: {e}")

def get_color(name):
    r, g, b = (int(v) for v in config.get('colors', name).split(','))
    return RGBColor(r, g, b)

client = OpenRGBClient()

keyboards = client.get_devices_by_type(DeviceType.KEYBOARD)
keyboard_name = config.get('keyboard', 'name').strip().lower()

device = None

if keyboard_name:
    matches = [k for k in keyboards if keyboard_name in k.name.lower()]
    if not matches:
        print(f'No keyboard matching "{keyboard_name}" found. Available keyboards:')
        for k in keyboards:
            print("  " + k.name)
        input("")
        raise SystemExit(1)
    device = matches[0]
else:
    try:
        device = keyboards[0]
    except IndexError:
        print("No keyboard found. Please make sure an OpenRGB compatible keyboard is connected. You may need to rescan for devices in OpenRGB.")
        input("")
        raise SystemExit(1)

ZONE = next((z for z in device.zones if z.type == ZoneType.MATRIX and z.matrix_map), None)
if ZONE is None:
    print(f'"{device.name}" has no per-key matrix layout in OpenRGB, so Snake can\'t be played on it.')
    input("")
    raise SystemExit(1)

print("""
  ▄█████ ▄▄  ▄▄  ▄▄▄  ▄▄ ▄▄ ▄▄▄▄▄ ▄▄▄▄   ▄▄▄   ▄▄▄  ▄▄▄▄  ▄▄▄▄  
  ▀▀▀▄▄▄ ███▄██ ██▀██ ██▄█▀ ██▄▄  ██▄██ ██▀██ ██▀██ ██▄█▄ ██▀██ 
  █████▀ ██ ▀██ ██▀██ ██ ██ ██▄▄▄ ██▄█▀ ▀███▀ ██▀██ ██ ██ ████▀ 


Controls: Arrows to move, Esc to quit, P to pause, Ctrl+Shift+Q to force quit, F1 to force into direct mode. F2 to load lighting backup.""")

ORIGINAL_MODE = device.modes[device.active_mode]
ORIGINAL_COLORS = list(device.colors)

def save_backup():
    try:
        try:
            backup = loads((BACKUP_PATH).read_text())
        except (OSError, ValueError):
            backup = {"backups": [{"mode": "", "colors": []}, {"mode": "", "colors": []}]}
        
        colors = []

        for color in ORIGINAL_COLORS:
            colors.append([color.red, color.green, color.blue])

        backup["backups"].append({"mode": ORIGINAL_MODE.name, "colors": colors})
        if len(backup["backups"]) > 1:
            backup["backups"].pop(0)

        BACKUP_PATH.write_text(dumps(backup))
    except OSError as e:
        print(f"Couldn't save backup: {e}")
    except KeyError:
        BACKUP_PATH.write_text("")
        save_backup()

backup_loaded = False

def load_backup():
    try:
        backup = loads((BACKUP_PATH).read_text())
    except (OSError, ValueError):
        print("\nNo backup found.")
        return

    try:
        backup = backup["backups"][0]
        
        colors = []
        for color in backup["colors"]:
            colors.append(RGBColor(color[0], color[1], color[2]))

        print("\nSetting mode...")
        target_mode = next((m for m in device.modes if m.name.lower() == backup["mode"].lower()), None)
        device.set_mode(target_mode)

        device.set_color(RGBColor(0, 0, 0))

        with device_lock:
            if lighting_restored:
                return
            try:
                device.set_colors(colors, fast=True)
            except OpenRGBDisconnected:
                client.connect()

        print("Succesfully loaded backup.")

        global backup_loaded
        backup_loaded = True
        input("")
        raise SystemExit(1)
    except KeyError:
        print("\nFailed to load backup.")

device_lock = threading.Lock()
lighting_restored = False

# save_backup()

# device.set_color(RGBColor(0, 0, 0))

# load_backup()

def restore_lighting():
    global lighting_restored, backup_loaded
    with device_lock:
        if lighting_restored or backup_loaded:
            return
        lighting_restored = True
        device.set_colors(ORIGINAL_COLORS)
        if ORIGINAL_MODE.name.lower() != "direct":
            device.set_mode(ORIGINAL_MODE)

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes

    _HANDLED_CONSOLE_EVENTS = {0, 1, 2, 5, 6}

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)
    def _console_ctrl_handler(event):
        if event not in _HANDLED_CONSOLE_EVENTS:
            return False
        try:
            restore_lighting()
        except Exception:
            pass
        os._exit(0)

    ctypes.windll.kernel32.SetConsoleCtrlHandler(_console_ctrl_handler, True)

if ORIGINAL_MODE.name.lower() != "direct":
    print("Switching to direct mode...")
    device.set_mode("Direct")

def normalize_key_name(name):
    name = name.lower()
    name = re.sub(r'^key\s*:\s*', '', name)
    name = re.sub(r'\s*led\s*\d+$', '', name)
    return re.sub(r'[^a-z0-9]', '', name)

CONTROL_KEY_ALIASES = {
    'escape': {'escape', 'esc'},
    'up arrow': {'uparrow', 'arrowup', 'up'},
    'down arrow': {'downarrow', 'arrowdown', 'down'},
    'left arrow': {'leftarrow', 'arrowleft', 'left'},
    'right arrow': {'rightarrow', 'arrowright', 'right'},
}

CONTROL_LED_IDS = set()
missing_controls = []

for control, aliases in CONTROL_KEY_ALIASES.items():
    ids = {led.id for led in device.leds if normalize_key_name(led.name) in aliases}
    if ids:
        CONTROL_LED_IDS |= ids
    else:
        missing_controls.append(control)

if missing_controls:
    print("Couldn't find LEDs for: " + ", ".join(missing_controls) + " (they won't be lit, but the game still works)")

NUMBER_KEY_ALIASES = {
    '0a': {'0'},
    '1a': {'1'},
    '2a': {'2'},
    '3a': {'3'},
    '4a': {'4'},
    '5a': {'5'},
    '6a': {'6'},
    '7a': {'7'},
    '8a': {'8'},
    '9a': {'9'},

    '1b': {'f1'},
    '2b': {'f2'},
    '3b': {'f3'},
    '4b': {'f4'},
    '5b': {'f5'},
    '6b': {'f6'},
    '7b': {'f7'},
    '8b': {'f8'},
    '9b': {'f9'},
    '10b': {'f10'},
    '11b': {'f11'},
    '12b': {'f12'},

    'p' : {'p'}
}

NUMBER_LED_IDS = {}

for control, aliases in NUMBER_KEY_ALIASES.items():
    for led in device.leds:
        if normalize_key_name(led.name) in aliases and control not in NUMBER_LED_IDS:
            NUMBER_LED_IDS[control] = led.id

GRID = [[-1 if i is None or ZONE.leds[i].id in CONTROL_LED_IDS else ZONE.leds[i].id
         for i in row]
        for row in ZONE.matrix_map]

class Game:
    GRID = GRID

    OFF_COLOR = get_color('off')
    APPLE_COLOR = get_color('apple')
    CONTROLS_COLOR = get_color('controls')
    PAUSE_COLOR = get_color('pause')
    DEATH_COLOR = get_color('death')

    START_LENGTH = config.getint('game', 'start_length')

    SIZE_X = len(GRID[0])
    SIZE_Y = len(GRID)

    START_X = min(config.getint('game', 'start_x'), SIZE_X - START_LENGTH)
    START_Y = max(min(config.getint('game', 'start_y'), SIZE_Y - 1), 0)

    INVINCIBLE = config.getboolean('game', 'invincible')

    SPEED_MULTIPLIER = config.getfloat('game', 'speed_multiplier')

    START_INTERVAL = config.getfloat('game', 'start_interval')
    END_INTERVAL = config.getfloat('game', 'end_interval')

    lock = threading.Lock()

    high_score = load_high_score()

    def __init__(self):
        min_x = 0

        for i, led in enumerate(GRID[self.START_Y]):
            if led != -1:
                min_x = i
                break

        Game.START_X = max(self.START_X, min_x)
        
        self.current_x = self.START_X + self.START_LENGTH - 1
        self.current_y = self.START_Y

        self.apple = [0, 0]

        self.frame_colors = [self.OFF_COLOR] * len(device.leds)

        for led_id in CONTROL_LED_IDS:
            self.frame_colors[led_id] = self.CONTROLS_COLOR

        self.direction = 1
        self.new_direction = 1
        self.buffer_direction = -1

        self.dead = False
        self.starting = False

        self.points = []

        for i in range(self.START_LENGTH):
            self.points.append([i + self.START_X, self.START_Y])

        self.speed = self.START_INTERVAL / self.SPEED_MULTIPLIER
        self.end_interval = self.END_INTERVAL / self.SPEED_MULTIPLIER

        self.max_score = len(self.get_free())
        self.score = 0

        print("\n-------- GAME START --------\n")
        # print("Max Score: " + str(self.max_score))
        print("\r\x1b[2KScore: " + str(self.score), end="", flush=True)

        self.speed_step = (self.speed - self.end_interval) / self.max_score
        self.speed += self.speed_step

        self.has_highscore = False

        self.paused = False

        self.won = False

        self.previous_p_color = None

        self.quitting = False

        self.make_apple()
    
    def on_press(self, key):
        EMERGENCY_HOTKEY.press(listener.canonical(key))

        if not self.dead and not self.starting and not self.won:
            if key == Key.f1:
                print("\r\x1b[2KChanging To Direct Mode...", end="", flush=True)
                with device_lock:
                    device.set_mode("Direct")
                    device.set_color(Game.OFF_COLOR)
                print("\r\x1b[2KScore: " + str(self.score), end="", flush=True)
                return
            elif key == Key.f2:
                load_backup()
                return
        
        try:
            if key.char == 'p' and not self.dead and not self.starting and not self.won:
                self.paused = not self.paused
                if self.paused:
                    print("\r\x1b[2KGame Paused Press P To Continue.", end="", flush=True)
                    for led_id in CONTROL_LED_IDS:
                        self.frame_colors[led_id] = self.PAUSE_COLOR

                    if 'p' in NUMBER_LED_IDS:
                        p_led = NUMBER_LED_IDS['p']
                        self.previous_p_color = self.frame_colors[p_led]

                        self.frame_colors[p_led] = self.CONTROLS_COLOR
                    
                    self.push_colors()
                else:
                    print("\r\x1b[2KScore: " + str(self.score), end="", flush=True)
                    for led_id in CONTROL_LED_IDS:
                        self.frame_colors[led_id] = self.CONTROLS_COLOR
                    
                    if 'p' in NUMBER_LED_IDS and self.previous_p_color != None:
                        self.frame_colors[NUMBER_LED_IDS['p']] = self.previous_p_color
                    
                    self.push_colors()
                return
        except AttributeError:
            pass

        if self.paused:
            return

        with self.lock:
            if self.direction == self.new_direction:
                if key == Key.up and self.direction != 2:
                    self.new_direction = 0
                elif key == Key.down and self.direction != 0:
                    self.new_direction = 2
                elif key == Key.right and self.direction != 3:
                    self.new_direction = 1
                elif key == Key.left and self.direction != 1:
                    self.new_direction = 3
            else:
                if key == Key.up and self.new_direction != 2:
                    self.buffer_direction = 0
                elif key == Key.down and self.new_direction != 0:
                    self.buffer_direction = 2
                elif key == Key.right and self.new_direction != 3:
                    self.buffer_direction = 1
                elif key == Key.left and self.new_direction != 1:
                    self.buffer_direction = 3

    def apply_direction(self):
        with self.lock:
            if self.direction == self.new_direction and self.buffer_direction != -1:
                self.direction = self.buffer_direction
                self.new_direction = self.buffer_direction
                self.buffer_direction = -1
            else:
                self.direction = self.new_direction

    def on_release(self, key):
        EMERGENCY_HOTKEY.release(listener.canonical(key))
        if key == keyboard.Key.esc:
            self.quitting = True
            return False

    def move_head(self):
        if self.direction == 0:
            for step in range(1, self.SIZE_Y + 1):
                next_y = (self.current_y - step) % self.SIZE_Y
                if self.GRID[next_y][self.current_x] != -1:
                    self.current_y = next_y
                    break
        elif self.direction == 1:
            for step in range(1, self.SIZE_X + 1):
                next_x = (self.current_x + step) % self.SIZE_X
                if self.GRID[self.current_y][next_x] != -1:
                    self.current_x = next_x
                    break
        elif self.direction == 2:
            for step in range(1, self.SIZE_Y + 1):
                next_y = (self.current_y + step) % self.SIZE_Y
                if self.GRID[next_y][self.current_x] != -1:
                    self.current_y = next_y
                    break
        elif self.direction == 3:
            for step in range(1, self.SIZE_X + 1):
                next_x = (self.current_x - step) % self.SIZE_X
                if self.GRID[self.current_y][next_x] != -1:
                    self.current_x = next_x
                    break
        
        self.current_x = min(self.SIZE_X - 1, max(0, self.current_x))
        self.current_y = min(self.SIZE_Y - 1, max(0, self.current_y))

        in_apple = self.current_x == self.apple[0] and self.current_y == self.apple[1]

        if [self.current_x, self.current_y] in (self.points if in_apple else self.points[1:]) and not self.INVINCIBLE:
            self.game_over()
            return False

        self.points.append([self.current_x, self.current_y])
        self.points.pop(0)

        if in_apple:
            self.points.insert(0, self.points[0])
            self.score += 1
            self.make_apple()
            if self.dead is False:
                print("\r\x1b[2KScore: " + str(self.score), end="", flush=True)

        return True

    def game_over(self):
        print("\r\x1b[2KGAME OVER!")
        print("Final Score: " + str(self.score))

        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)
            print("New High Score!")
            self.has_highscore = True

        print("High Score: " + str(self.high_score))

        self.dead = True
        self.draw_point(self.apple, self.OFF_COLOR)
        self.end_animation()
        sleep(0.5)

    def end_animation(self):
        for point in self.points:
            self.draw_point(point, self.DEATH_COLOR)
        
        self.push_colors()

        if len(self.points) <= 0:
            self.starting = True
            self.show_number(self.score)
            return
        
        if len(self.points) > 0:
            point = self.points.pop(-1)
            self.draw_point(point, self.OFF_COLOR)
    
    def show_number(self, number):
        digits = list(str(number))

        leds = []

        if number < 10:
            leds.append(digits[0] + 'a')
        elif number < 100:
            leds.append(digits[0] + 'b')
            leds.append(digits[1] + 'a')
        elif number < 130:
            new_number = digits[0] + digits[1]
            leds.append(new_number + 'b')
            leds.append(digits[2] + 'a')

        for _ in range(6):
            if self.quitting:
                return
            self.show_digits(leds, 255)
            sleep(0.25)
            self.show_digits(leds, 150)
            sleep(0.25)

        self.show_digits(leds, 0)

    def show_digits(self, digits, strength):
        for led in digits:
            if led not in NUMBER_LED_IDS:
                continue
            if strength == 0:
                self.frame_colors[NUMBER_LED_IDS[led]] = self.OFF_COLOR
            else:
                self.frame_colors[NUMBER_LED_IDS[led]] = RGBColor(strength if not self.has_highscore else 0, strength if self.has_highscore else int(strength * 0.5), 0)

        self.push_colors()

    def start_animation(self):
        self.points.append([len(self.points) + self.START_X, self.START_Y])

        self.draw_point(self.points[-1], self.get_point_color(self.START_LENGTH, len(self.points) - 1))

        self.push_colors()

        if len(self.points) >= self.START_LENGTH:
            with self.lock:
                self.__init__()
            self.draw([0, 0])
            sleep(1)

    def draw_point(self, point, color):
        led_idx = self.GRID[point[1]][point[0]]
        if led_idx != -1:
            self.frame_colors[led_idx] = color

    def get_point_color(self, length, index):
        a = min(int(((255 / length) * index * 1) + 1), 255)
        b = min(int((((255 / length) * (length - index) * 1) + 1) * 0.4), 255)
        return RGBColor(0, a, b)

    def draw(self, old_point):
        old_idx = self.GRID[old_point[1]][old_point[0]]
        if old_idx != -1:
            self.frame_colors[old_idx] = self.OFF_COLOR

        length = len(self.points) - 1
        for i, point in enumerate(self.points):
            led_idx = self.GRID[point[1]][point[0]]
            if led_idx != -1:
                self.frame_colors[led_idx] = self.get_point_color(length, i)

        self.draw_point(self.apple, self.APPLE_COLOR)

        self.push_colors()

    def push_colors(self):
        with device_lock:
            if lighting_restored or backup_loaded:
                return
            try:
                device.set_colors(self.frame_colors, fast=True)
            except OpenRGBDisconnected:
                client.connect()

    def get_free(self):
        return [[x, y] for y in range(self.SIZE_Y) for x in range(self.SIZE_X)
                if self.GRID[y][x] != -1 and [x, y] not in self.points]

    def make_apple(self):
        free = self.get_free()

        if not free or len(free) == 0:
            self.win()
            return

        self.apple = random.choice(free)
        self.draw_point(self.apple, self.APPLE_COLOR)

        self.speed -= self.speed_step

    def win(self):
        self.won = True

        print("\r\x1b[2KCongratulations You Win!")
        print("Final Score: " + str(self.score))

        if self.score > self.high_score:
            self.high_score = self.score
            save_high_score(self.high_score)
            print("New High Score!")
            self.has_highscore = True

        print("High Score: " + str(self.high_score))

        for _ in range(8):
            for i, _ in enumerate(self.frame_colors):
                self.frame_colors[i] = RGBColor(0, 255, 0)
            self.push_colors()
            sleep(0.25)
            for i, _ in enumerate(self.frame_colors):
                self.frame_colors[i] = RGBColor(0, 150, 0)
            self.push_colors()
            sleep(0.25)
        
        for i, _ in enumerate(self.frame_colors):
            self.frame_colors[i] = RGBColor(0, 0, 0)
        for led_id in CONTROL_LED_IDS:
            self.frame_colors[led_id] = self.CONTROLS_COLOR
        self.push_colors()
        sleep(0.25)

        self.dead = True
        self.points = []
        self.starting = True

device.set_color(Game.OFF_COLOR)

game = Game()

def emergency_exit():
    print("\nEmergency exit!")
    t = threading.Thread(target=restore_lighting, daemon=True)
    t.start()
    t.join(1)
    os._exit(1)

EMERGENCY_HOTKEY = keyboard.HotKey(keyboard.HotKey.parse('<ctrl>+<shift>+q'), emergency_exit)

listener = keyboard.Listener(on_press=game.on_press, on_release=game.on_release, suppress=config.getboolean('keyboard', 'keyboard_suppression'))
listener.start()

if game.move_head():
    game.draw([0, 0])

sleep(0.5)

try:
    last_paused = False

    while listener.is_alive():
        if not game.dead:
            if game.paused:
                sleep(0.1)
                continue

            if last_paused:
                sleep(0.25)

            old_point = game.points[0]

            game.apply_direction()

            if game.move_head():
                game.draw(old_point)
            
            sleep(game.speed)
        else:
            if game.starting:
                game.start_animation()
            else:
                game.end_animation()

            sleep(0.1)
        
        last_paused = game.paused
finally:
    listener.stop()
    restore_lighting()
