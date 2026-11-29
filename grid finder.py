from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType

from time import sleep
from pynput import keyboard
from pynput.keyboard import Key

# 1. Connect to the local OpenRGB SDK server
client = OpenRGBClient()

# 2. List all detected RGB devices
print(client.devices)

# 3. Select a specific device (by index, type, or name)
device = client.get_devices_by_type(DeviceType.KEYBOARD)[0]
# Or select all devices at once

device.set_color(RGBColor(0, 255, 0))
print("run")

# You can also use HEX or HSV values
# client.set_color(RGBColor.fromHEX("#bbff00"))
# client.set_color(RGBColor.fromHSV(240, 100, 100))

# 5. Switch lighting modes (e.g., 'direct', 'breathing', 'rainbow')
# keyboard.set_mode('direct')

count = 6
device.leds[count].set_color(RGBColor(255, 0, 0))

keys = []

def on_press(key):
    if key == Key.up or key == Key.down or key == Key.right or key == Key.left: 
        device.set_color(RGBColor(0, 255, 0))
    
    global count
    if key == Key.up:
        count -= 1
        device.leds[count].set_color(RGBColor(255, 0, 0))
    elif key == Key.down:
        count += 1
        device.leds[count].set_color(RGBColor(255, 0, 0))
    if key == Key.right:
        count += 5
        device.leds[count].set_color(RGBColor(255, 0, 0))
    elif key == Key.left:
        count -= 5
        device.leds[count].set_color(RGBColor(255, 0, 0))
    elif key == Key.alt_l:
        keys.append(count)

        print(keys)
    elif key == Key.ctrl_l:
        keys.pop()

        print(keys)
    else:
        return
    
    print(count)

def on_release(key):
    if key == keyboard.Key.esc:
        return False

listener = keyboard.Listener(on_press=on_press, on_release=on_release, suppress=True)
listener.start()

try:
    while listener.is_alive():
        # if running_mode == "NORMAL":
        #     print("Running main task...")
        # else:
        #     print("Paused... press 'r' to resume.")

        sleep(0.1)
finally:
    listener.stop()
