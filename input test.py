import time
from pynput import keyboard
from pynput.keyboard import Key

# Shared variable to communicate between the listener and your main loop
running_mode = "NORMAL"

def on_press(key):
  global running_mode
  if key == Key.left:
    print("left")


def on_release(key):
  if key == keyboard.Key.esc:
    # Returning False stops the listener thread
    return False


# 1. Start the listener in a non-blocking background thread
listener = keyboard.Listener(on_press=on_press, on_release=on_release)
listener.start()

# 2. Run your main logic while the listener is active
try:
  while listener.is_alive():
    if running_mode == "NORMAL":
      print("Running main task...")
    else:
      print("Paused... press 'r' to resume.")

    time.sleep(0.5)
finally:
  # Ensure the listener cleans up if your main loop crashes or hits Ctrl+C
  listener.stop()
