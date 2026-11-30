from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType, OpenRGBDisconnected, ZoneType

from time import sleep
from pynput import keyboard
from pynput.keyboard import Key

import random

client = OpenRGBClient()

device = client.get_devices_by_type(DeviceType.KEYBOARD)[0]
if device.modes[device.active_mode].name.lower() != "direct":
    device.set_mode("Direct")

ZONE = next(z for z in device.zones if z.type == ZoneType.MATRIX and z.matrix_map)

LED_MAP = {led.name.lower(): led for led in device.leds}

def find_led_ids(name):
    """Returns the device LED ids for a key name, including a secondary "LED 2" if present."""
    return [LED_MAP[n].id for n in (name, f"{name} led 2") if n in LED_MAP]

CONTROL_KEY_NAMES = [
    'key: escape',
    'key: up arrow',
    'key: down arrow',
    'key: left arrow',
    'key: right arrow',
]
CONTROL_LED_IDS = {i for name in CONTROL_KEY_NAMES for i in find_led_ids(name)}

# Matrix map ids are zone-relative; convert to device ids and drop the control keys
GRID = [[-1 if i is None or ZONE.leds[i].id in CONTROL_LED_IDS else ZONE.leds[i].id
         for i in row]
        for row in ZONE.matrix_map]

class Game:
    SPECIAL_KEYS = {
        'esc': 'key: escape',
        'caps_lock': 'key: caps lock',
        'shift': 'key: left shift',
        'shift_l': 'key: left shift',
        'shift_r': 'key: right shift',
        'ctrl': 'key: left control',
        'ctrl_l': 'key: left control',
        'ctrl_r': 'key: right control',
        'cmd': 'key: left windows',
        'cmd_l': 'key: left windows',
        'alt': 'key: left alt',
        'alt_l': 'key: left alt',
        'alt_r': 'key: right alt',
        'alt_gr': 'key: right alt',
        'menu': 'key: menu',
        'print_screen': 'key: print screen',
        'scroll_lock': 'key: scroll lock',
        'pause': 'key: pause/break',
        'page_up': 'key: page up',
        'page_down': 'key: page down',
        'up': 'key: up arrow',
        'down': 'key: down arrow',
        'left': 'key: left arrow',
        'right': 'key: right arrow',
        'num_lock': 'key: num lock',
        'media_previous': 'key: media previous',
        'media_play_pause': 'key: media play/pause',
        'media_next': 'key: media next',
    }
    SHIFTED_CHARS = {
        '~': '`', '!': '1', '@': '2', '#': '3', '$': '4', '%': '5',
        '^': '6', '&': '7', '*': '8', '(': '9', ')': '0', '_': '-',
        '+': '=', '{': '[', '}': ']', '|': '\\', ':': ';', '"': "'",
        '<': ',', '>': '.', '?': '/'
    }

    GRID = GRID

    DEFAULT_COLOR = RGBColor(50, 50, 50)
    OFF_COLOR = RGBColor(0, 0, 0)
    ON_COLOR = RGBColor(255, 0, 0)
    APPLE_COLOR = RGBColor(255, 0, 0)
    CONTROLS_COLOR = RGBColor(255, 255, 255)

    LED_MAP = LED_MAP

    SIZE_X = len(GRID[0])
    SIZE_Y = len(GRID)

    START_X = 2
    START_Y = 3

    START_LENGTH = 3

    INVINCIBLE = False

    def __init__(self):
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
        
        self.make_apple()

    def get_leds_for_key(self, key):
        """Returns a list of matching OpenRGB LED objects (handles dual-LED keys)."""
        base_name = None

        try:
            # Standard character keys
            if key.char:
                char = self.SHIFTED_CHARS.get(key.char, key.char.lower())
                if char == '\\':
                    base_name = 'key: \\ (ansi)'
                else:
                    base_name = f'key: {char}'
        except AttributeError:
            # Special keys
            if key.name in self.SPECIAL_KEYS:
                base_name = self.SPECIAL_KEYS[key.name]
            else:
                # Matches tab, space, enter, backspace, insert, delete, home, end, f1-f12
                base_name = f'key: {key.name}'

        if not base_name:
            return []

        # Return both the primary LED and secondary "LED 2" if the key has one
        matched_leds = []
        if base_name in self.LED_MAP:
            matched_leds.append(self.LED_MAP[base_name])
        if f"{base_name} led 2" in self.LED_MAP:
            matched_leds.append(self.LED_MAP[f"{base_name} led 2"])

        return matched_leds

    def on_press(self, key):
        # for led in self.get_leds_for_key(key):
        #     self.frame_colors[led.id] = RGBColor(0, 0, 255)

        if key == Key.f1:
            print("Changing To Direct Mode")
            device.set_mode("Direct")
            return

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
            

    def on_release(self, key):
        if key == keyboard.Key.esc:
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

        if [self.current_x, self.current_y] in (self.points if in_apple else self.points[1:]):
            self.game_over()
            return False

        self.points.append([self.current_x, self.current_y])
        self.points.pop(0)

        if in_apple:
            self.points.insert(0, self.points[0])
            self.make_apple()

        return True

    def game_over(self):
        if self.INVINCIBLE: return

        print("GAME OVER")

        self.dead = True
        self.draw_point(self.apple, self.OFF_COLOR)
        self.end_animation()
        sleep(0.5)

    def end_animation(self):
        for point in self.points:
            self.draw_point(point, RGBColor(255, 0, 0))
        
        self.push_colors()

        if len(self.points) <= 0:
            self.starting = True
            sleep(0.5)
            return
        
        if len(self.points) > 0:
            point = self.points.pop(-1)
            self.draw_point(point, self.OFF_COLOR)

    def start_animation(self):
        self.points.append([len(self.points) + self.START_X, self.START_Y])

        self.draw_point(self.points[-1], self.get_point_color(self.START_LENGTH, len(self.points) - 1))

        self.push_colors()

        if len(self.points) >= self.START_LENGTH:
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
        try:
            device.set_colors(self.frame_colors, fast=True)
        except OpenRGBDisconnected:
            client.connect()

    def make_apple(self):
        position = None

        while position is None:
            point = [random.randint(0, self.SIZE_X - 1), random.randint(0, self.SIZE_Y - 1)]

            if point not in self.points and self.GRID[point[1]][point[0]] != -1:
                position = point

        self.apple = position

        self.draw_point(self.apple, self.APPLE_COLOR)

        print("Apple: " + str(position))

game = Game()

device.set_color(game.OFF_COLOR)

listener = keyboard.Listener(on_press=game.on_press, on_release=game.on_release, suppress=True)
listener.start()

if game.move_head():
    game.draw([0, 0])

sleep(0.5)

try:
    while listener.is_alive():
        if not game.dead:
            old_point = game.points[0]

            if game.direction == game.new_direction and game.buffer_direction != -1:
                game.direction = game.buffer_direction
                game.new_direction = game.buffer_direction
                game.buffer_direction = -1
            else:
                game.direction = game.new_direction

            if game.move_head():
                game.draw(old_point)
            
            sleep(0.25)
        else:
            if game.starting:
                game.start_animation()
            else:
                game.end_animation()

            sleep(0.1)
finally:
    listener.stop()
    device.set_color(Game.DEFAULT_COLOR)
