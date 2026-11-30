from openrgb import OpenRGBClient
from openrgb.utils import RGBColor, DeviceType, OpenRGBDisconnected

from time import sleep
from pynput import keyboard
from pynput.keyboard import Key

from openrgb.utils import ZoneType

client = OpenRGBClient()

device = client.get_devices_by_type(DeviceType.KEYBOARD)[0]
if device.modes[device.active_mode].name.lower() != "direct":
    device.set_mode("Direct")

device.set_color(RGBColor(0, 0, 0))

zone = next(z for z in device.zones if z.type == ZoneType.MATRIX and z.matrix_map)


GRID = [[-1 if i is None else zone.id + i for i in row]
        for row in zone.matrix_map]

print(zone)
print(GRID)

for row in GRID:
    for led in row:
        if led != -1:
            device.leds[led].set_color(RGBColor(255, 0, 0))

def on_press(key):
    print(key)   

def on_release(key):
    if key == keyboard.Key.esc:
        return False

# listener = keyboard.Listener(on_press=on_press, on_release=on_release, suppress=True)
# listener.start()

# try:
#     while listener.is_alive():
#         sleep(0.1)
# finally:
#     listener.stop()
