from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType, OpenRGBDisconnected

from time import sleep
from pynput import keyboard
from pynput.keyboard import Key

import random

client = OpenRGBClient()

GRID = [
    [-1, -1, 9, 15, 20, 25, -1, 35, 40, 45, 50, 56, 62, 67, 72, 75, 79, 84], 
    [1, 6, 10, 16, 21, 26, 30, 36, 41, 46, 51, 57, 63, -1, 68, 76, 80, 85], 
    [2, 11, 17, 22, 27, 31, 37, 42, 47, 52, 58, 64, 69, -1, 70, 77, 81, 86], 
    [3, 12, 18, 23, 28, 32, 38, 43, 48, 53, 59, 65, -1, -1, 73, -1, -1, -1], 
    [4, 13, 19, 24, 29, 33, 39, 44, 49, 54, 60, -1, -1, -1, 71, -1, -1, -1], 
    [5, 8, 14, -1, -1, 34, -1, -1, -1, 55, -1, -1, 66, -1, 74, -1, -1, -1]
]

OFF_COLOR = RGBColor(0, 0, 0)
ON_COLOR = RGBColor(255, 0, 0)
APPLE_COLOR = RGBColor(255, 0, 0)
CONTROLS_COLOR = RGBColor(0, 0, 255)

device = client.get_devices_by_type(DeviceType.KEYBOARD)[0]
if device.modes[device.active_mode].name.lower() != "direct":
    device.set_mode("Direct")

device.set_color(OFF_COLOR)

LED_MAP = {led.name.lower(): led for led in device.leds}

SIZE_X = len(GRID[0])
SIZE_Y = len(GRID)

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

    def __init__(self):
        self.start()

    def start(self):
        self.current_x = 3
        self.current_y = 3

        self.apple = [0, 0]

        self.frame_colors = [OFF_COLOR] * len(device.leds)

        self.frame_colors[82] = CONTROLS_COLOR
        self.frame_colors[87] = CONTROLS_COLOR
        self.frame_colors[83] = CONTROLS_COLOR
        self.frame_colors[78] = CONTROLS_COLOR
        self.frame_colors[0] = CONTROLS_COLOR

        self.start_frame_colors = self.frame_colors

        self.direction = 1
        self.new_direction = 1

        self.dead = False

        self.points = []

        for _ in range(3):
            self.points.append([3, 3])

    def get_leds_for_key(self, key):
        """Returns a list of matching OpenRGB LED objects (handles dual-LED keys)."""
        base_name = None

        try:
            # Standard character keys
            if key.char:
                char = SHIFTED_CHARS.get(key.char, key.char.lower())
                if char == '\\':
                    base_name = 'key: \\ (ansi)'
                else:
                    base_name = f'key: {char}'
        except AttributeError:
            # Special keys
            if key.name in SPECIAL_KEYS:
                base_name = SPECIAL_KEYS[key.name]
            else:
                # Matches tab, space, enter, backspace, insert, delete, home, end, f1-f12
                base_name = f'key: {key.name}'

        if not base_name:
            return []

        # Return both the primary LED and secondary "LED 2" if the key has one
        matched_leds = []
        if base_name in LED_MAP:
            matched_leds.append(LED_MAP[base_name])
        if f"{base_name} led 2" in LED_MAP:
            matched_leds.append(LED_MAP[f"{base_name} led 2"])

        return matched_leds

    def on_press(self, key):
        for led in get_leds_for_key(key):
            frame_colors[led.id] = RGBColor(0, 0, 255)

        global direction, new_direction
        if key == Key.up and direction != 2:
            new_direction = 0
        elif key == Key.down and direction != 0:
            new_direction = 2
        elif key == Key.right and direction != 3:
            new_direction = 1
        elif key == Key.left and direction != 1:
            new_direction = 3
        else:
            return

    def on_release(self, key):
        if key == keyboard.Key.esc:
            return False

    def move_head(self):
        global current_x, current_y, direction, points

        if direction == 0:
            for step in range(1, SIZE_Y + 1):
                next_y = (current_y - step) % SIZE_Y
                if GRID[next_y][current_x] != -1:
                    current_y = next_y
                    break
        elif direction == 1:
            for step in range(1, SIZE_X + 1):
                next_x = (current_x + step) % SIZE_X
                if GRID[current_y][next_x] != -1:
                    current_x = next_x
                    break
        elif direction == 2:
            for step in range(1, SIZE_Y + 1):
                next_y = (current_y + step) % SIZE_Y
                if GRID[next_y][current_x] != -1:
                    current_y = next_y
                    break
        elif direction == 3:
            for step in range(1, SIZE_X + 1):
                next_x = (current_x - step) % SIZE_X
                if GRID[current_y][next_x] != -1:
                    current_x = next_x
                    break
        
        current_x = min(SIZE_X - 1, max(0, current_x))
        current_y = min(SIZE_Y - 1, max(0, current_y))

        if [current_x, current_y] in points:
            game_over()
            return False

        points.append([current_x, current_y])
        points.pop(0)

        if current_x == apple[0] and current_y == apple[1]:
            points.insert(0, points[0])
            make_apple()

        return True

    def game_over(self):
        print("GAME OVER")

        global dead, frame_colors
        dead = True
        draw_point(apple, OFF_COLOR)
        end_animation()
        sleep(0.5)

    def end_animation(self):
        print(points)

        for point in points:
            draw_point(point, RGBColor(255, 0, 0))
        
        try:
            device.set_colors(frame_colors, fast=True)
        except OpenRGBDisconnected:
            client.connect()
        
        if len(points) > 0:
            point = points.pop(-1)
            draw_point(point, OFF_COLOR)

    def draw_point(self, point, color):
        led_idx = GRID[point[1]][point[0]]
        if led_idx != -1:
            frame_colors[led_idx] = color

    def draw(self, old_point):
        global current_x, current_y, points

        old_idx = GRID[old_point[1]][old_point[0]]
        if old_idx != -1:
            frame_colors[old_idx] = OFF_COLOR

        length = len(points) - 1
        for i, point in enumerate(points):
            led_idx = GRID[point[1]][point[0]]
            if led_idx != -1:
                r = min(int(((255 / length) * i * 1) + 1), 255)
                g = min(int((((255 / length) * (length - i) * 1) + 1) * 0.4), 255)
                frame_colors[led_idx] = RGBColor(0, r, g)
        
        try:
            device.set_colors(frame_colors, fast=True)
        except OpenRGBDisconnected:
            client.connect()

    def make_apple(self):
        global points, apple

        position = None

        while (position == None):
            point = [random.randint(0, SIZE_X - 1), random.randint(0, SIZE_Y - 1)]

            if not point in points and GRID[point[1]][point[0]] != -1:
                position = point

        draw_point(position, APPLE_COLOR)

        apple = position

        print(position)

make_apple()

listener = keyboard.Listener(on_press=on_press, on_release=on_release, suppress=True)
listener.start()

try:
    while listener.is_alive():
        if not dead:
            old_point = points[0]
            direction = new_direction

            if move_head():
                draw(old_point)
            
            sleep(0.25)
        else:
            end_animation()

            sleep(0.1)
finally:
    listener.stop()
