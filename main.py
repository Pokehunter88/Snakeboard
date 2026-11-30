from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType, OpenRGBDisconnected

from time import sleep
from pynput import keyboard
from pynput.keyboard import Key

import random

client = OpenRGBClient()

device = client.get_devices_by_type(DeviceType.KEYBOARD)[0]
if device.modes[device.active_mode].name.lower() != "direct":
    device.set_mode("Direct")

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

    GRID = [
        [-1, -1, 9, 15, 20, 25, -1, 35, 40, 45, 50, 56, 62, 67, 72, 75, 79, 84], 
        [1, 6, 10, 16, 21, 26, 30, 36, 41, 46, 51, 57, 63, -1, 68, 76, 80, 85], 
        [2, 11, 17, 22, 27, 31, 37, 42, 47, 52, 58, 64, 69, -1, 70, 77, 81, 86], 
        [3, 12, 18, 23, 28, 32, 38, 43, 48, 53, 59, 65, -1, -1, 73, -1, -1, -1], 
        [4, 13, 19, 24, 29, 33, 39, 44, 49, 54, 60, -1, -1, -1, 71, -1, -1, -1], 
        [5, 8, 14, -1, -1, 34, -1, -1, -1, 55, -1, -1, 66, -1, 74, -1, -1, -1]
    ]

    DEFAULT_COLOR = RGBColor(50, 50, 50)
    OFF_COLOR = RGBColor(0, 0, 0)
    ON_COLOR = RGBColor(255, 0, 0)
    APPLE_COLOR = RGBColor(255, 0, 0)
    CONTROLS_COLOR = RGBColor(255, 255, 255)

    LED_MAP = {led.name.lower(): led for led in device.leds}

    SIZE_X = len(GRID[0])
    SIZE_Y = len(GRID)

    def __init__(self):
        self.current_x = 3
        self.current_y = 3

        self.apple = [0, 0]

        self.frame_colors = [self.OFF_COLOR] * len(device.leds)

        self.frame_colors[82] = self.CONTROLS_COLOR
        self.frame_colors[87] = self.CONTROLS_COLOR
        self.frame_colors[83] = self.CONTROLS_COLOR
        self.frame_colors[78] = self.CONTROLS_COLOR
        self.frame_colors[0] = self.CONTROLS_COLOR

        self.start_frame_colors = self.frame_colors

        self.direction = 1
        self.new_direction = 1
        self.buffer_direction = -1

        self.dead = False
        self.starting = False

        self.points = []

        for i in range(3):
            self.points.append([i + 1, 3])
        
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
                return
        else:
            if key == Key.up and self.new_direction != 2:
                self.buffer_direction = 0
            elif key == Key.down and self.new_direction != 0:
                self.buffer_direction = 2
            elif key == Key.right and self.new_direction != 3:
                self.buffer_direction = 1
            elif key == Key.left and self.new_direction != 1:
                self.buffer_direction = 3
            else:
                return
            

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

        if [self.current_x, self.current_y] in self.points:
            self.game_over()
            return False

        self.points.append([self.current_x, self.current_y])
        self.points.pop(0)

        if self.current_x == self.apple[0] and self.current_y == self.apple[1]:
            self.points.insert(0, self.points[0])
            self.make_apple()

        return True

    def game_over(self):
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
        self.points.append([len(self.points) + 1, 3])

        self.draw_point(self.points[-1], self.get_point_color(3, len(self.points)))

        self.push_colors()

        if len(self.points) >= 3:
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

        while (position == None):
            point = [random.randint(0, self.SIZE_X - 1), random.randint(0, self.SIZE_Y - 1)]

            if not point in self.points and self.GRID[point[1]][point[0]] != -1:
                position = point

        self.apple = position

        self.draw_point(self.apple, self.APPLE_COLOR)

        print("Apple: " + str(position))

game = Game()

device.set_color(game.OFF_COLOR)

listener = keyboard.Listener(on_press=game.on_press, on_release=game.on_release, suppress=True)
listener.start()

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
    device.leds[76].set_color(Game.APPLE_COLOR)
