from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType

from time import sleep
from pynput import keyboard
from pynput.keyboard import Key

client = OpenRGBClient()

grid = [
    [-1, -1, 9, 15, 20, 25, -1, 35, 40, 45, 50, 56, 62, 67, 72, 75, 79, 84], 
    [1, 6, 10, 16, 21, 26, 30, 36, 41, 46, 51, 57, 63, 68, -1, 76, 80, 85], 
    [2, 11, 17, 22, 27, 31, 37, 42, 47, 52, 58, 64, 69, 70, -1, 77, 81, 86], 
    [3, 12, 18, 23, 28, 32, 38, 43, 48, 53, 59, 65, -1, 73, -1, -1, -1, -1], 
    [4, 13, 19, 24, 29, 33, 39, 44, 49, 54, 60, -1, -1, 71, -1, -1, -1, -1], 
    [5, 8, 14, -1, -1, 34, -1, -1, -1, 55, -1, -1, 66, 74, -1, -1, -1, -1]
]

off_color = RGBColor(0, 50, 0)
on_color = RGBColor(255, 0, 0)

device = client.get_devices_by_type(DeviceType.KEYBOARD)[0]
device.set_color(off_color)

led_map = {led.name.lower(): led for led in device.leds}

current_x = 3
current_y = 3
device.leds[grid[current_y][current_x]].set_color(RGBColor(255, 0, 0))

keys = []

direction = 1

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

def get_leds_for_key(key):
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
    if base_name in led_map:
        matched_leds.append(led_map[base_name])
    if f"{base_name} led 2" in led_map:
        matched_leds.append(led_map[f"{base_name} led 2"])

    return matched_leds

def on_press(key):
    for led in get_leds_for_key(key):
        led.set_color(RGBColor(0, 0, 255))

    global direction
    if key == Key.up:
        direction = 0
    elif key == Key.down:
        direction = 2
    elif key == Key.right:
        direction = 1
    elif key == Key.left:
        direction = 3
    else:
        return

def on_release(key):
    if key == keyboard.Key.esc:
        return False

def move_head():
    global current_x, current_y, direction

    if direction == 0:
        current_y -= 1
    elif direction == 1:
        current_x += 1
    elif direction == 2:
        current_y += 1
    elif direction == 3:
        current_x -= 1
    
    current_x = min(17, max(0, current_x))
    current_y = min(5, max(0, current_y))

listener = keyboard.Listener(on_press=on_press, on_release=on_release, suppress=True)
listener.start()

try:
    while listener.is_alive():
        sleep(0.25)

        move_head()

        device.set_color(off_color)
        if grid[current_y][current_x] != -1:
            device.leds[grid[current_y][current_x]].set_color(on_color)

        print(str(current_x) + ", " + str(current_y))
finally:
    listener.stop()
