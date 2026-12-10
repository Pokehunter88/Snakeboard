## ![Snakeboard](https://github.com/user-attachments/assets/576c5078-4709-4b5a-8951-31580c148229 "Snakeboard Banner")

[![Latest Release](https://img.shields.io/github/v/release/Pokehunter88/Snakeboard?label=latest%20stable)](https://github.com/Pokehunter88/Snakeboard/releases/latest)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)

Play Snake using your own keyboards RGB lights. Built with Python and [OpenRGB](https://openrgb.org) using [OpenRGB-Python](https://github.com/jath03/openrgb-python)

![example](https://github.com/user-attachments/assets/91c1ed92-7d2c-4e37-aff3-1914efe9fa84)

# How It Works

It uses the OpenRGB SDK through the OpenRGB-Python client to connect to your keyboard, then it switches your keyboard to direct mode then controls the per-key LEDs using pynput for keyboard inputs. It uses the LED matrix from your keyboard as a grid, which may work better or worse on some keyboards. On exit it then returns your keyboard lighting back to how it started.

The reason I built it was because I haven't really seen anyone else try to build a game that uses keyboard lighting as a display for the game. Plus, it also works as a good fidget game while doing other things.

# Requirements

* **IMPORTANT: An [OpenRGB](https://openrgb.org) compatible keyboard with a per-key matrix layout becuase the game will not work without one.**
* [OpenRGB](https://openrgb.org) installed with the SDK Server started.
* Windows operating system. The game has not been tested on other operating systems, so it may not function.
* Only required if your running from the source: Python 3.13 (may work on older versions but I have not tested it)

# Installation

* You can download the latest release exe for Windows from [Releases](https://github.com/Pokehunter88/Snakeboard/releases/latest). Just make sure that [OpenRGB](https://openrgb.org) is installed with the SDK Server started
* To run from source:
    * Clone the repository `git clone https://github.com/Pokehunter88/Snakeboard.git && cd Snakeboard`.
    * Create and activate a venv `python -m venv venv && venv\Scripts\activate.bat`.
    * Run `pip install -r requirements.txt` then `python main.py`.

# How To Play

Move around the keyboard and try to get the apples (red keys) to grow your snake. Just don't run into yourself or you lose. The more apples you get the higher your score is and the faster the snake moves. You can see your score on the number keys at the end or in the console. Try to fill the whole keyboard up to win!

Controls:
* Arrow keys: move
* P: pause
* Esc: quit
* F1: switch back to direct mode. This can be useful if another app takes over lighting or if its simply not showing the games lighting for whatever reason.
* F2: loads a backup from the last time you ran the game. You can use it to restore your lighting if the game crashes.

# Configuration

You can configure settings about your game in `config.ini`.

Game section:
* start_length: the start length of your snake.
* start_x/y: the start position of your snake. You may need to adjust this if it doesn't start right
* invincible: makes you unable to die.
* speed_multiplier: how fast you want your snake to move
* start_interval: the frame interval for the game at the start.
* end_interval: the frame interval for the game at the end when you fill the keyboard.

Keyboard section:
* name: the name of your keyboard in OpenRGB. Leave blank to use the first keyboard found.
* keyboard_suppression: enable if you want to suppress all keystrokes for everything, except the game.

Color section has the RGB colors for different parts of the game.

# Troubleshooting

* "No keyboard found": check that the SDK server is running, then rescan devices in OpenRGB.
* "No keyboard matching X": it prints the list of available names, so copy one into `config.ini`.
* "No per-key matrix layout": that keyboard isn't supported.
* Some keys don't light up: those LEDs weren't found, but the game still works.
* Lighting stuck after a crash: launch the game again and press F2 to restore the lighting.

# Building It Yourself

* Run `build.bat` (it needs a venv with PyInstaller) and the output will go to `dist/Snakeboard.exe`.

# Credits & License

* Credit [OpenRGB](https://openrgb.org), [OpenRGB-Python](https://github.com/jath03/openrgb-python) and [pynput](https://pypi.org/project/pynput/)
* "Licensed under GPL-3.0, see LICENSE."
