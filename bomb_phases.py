#################################
# CSC 102 Defuse the Bomb Project
# GUI, component, and game class definitions
# Team: Kanen Lacasse, Rylan Heidel, Gabe Pereira, James Bak
#################################

# import the configs
from bomb_configs import *
# other imports
from tkinter import *
import tkinter
import tkinter.font as tkfont
from threading import Thread
from time import sleep, monotonic
from math import ceil
import os
import sys
from random import Random

# chalk colors used on the LCD
WHITE = "#f7f7f2"   # normal text (white chalk)
YELLOW = "#fff09a"  # titles and highlights (yellow chalk)
GREEN = "#b5f5c5"   # correct answers (green chalk)
RED = "#ffa3a3"     # wrong answers (red chalk)
FADED = "#c9d8cd"   # less important text (half-erased chalk)
BOARD = "#295439"   # the chalkboard's green (fills any edges the background image doesn't cover)
WOOD = "#5e3824"    # the chalk tray's brown (used for the on-screen buttons)
# the boot text font (a typewriter-style font)
FONT = "DejaVu Sans Mono"
# the headline font: the first of these that is installed is used
#  (ChunkFive matches the slides; DejaVu Serif comes with Raspberry Pi OS)
TITLE_FONTS = ("ChunkFive", "ChunkFive Roman", "Alfa Slab One", "Rockwell", "Roboto Slab", "DejaVu Serif")

###########
# functions
###########
# reads a list of GPIO input pins and returns their states as a bit string (e.g., "0110")
#  each pin is read twice, a short time apart, and only a stable reading is accepted (debouncing)
def read_pins(pins):
    while (True):
        first = [ pin.value for pin in pins ]
        sleep(0.05)
        second = [ pin.value for pin in pins ]
        if (first == second):
            return "".join("1" if value else "0" for value in second)

#########
# classes
#########
# the LCD display GUI: everything is drawn on a chalkboard
class Lcd(Frame):
    def __init__(self, window):
        super().__init__(window, bg=BOARD)
        self._window = window
        # paint the window itself chalkboard-green right away
        window.configure(bg=BOARD)
        # make the GUI fullscreen (FULLSCREEN = False in bomb_configs.py shows it in a normal window instead)
        #  (it waits until the window has opened first, since going fullscreen instantly can leave a black screen on the Pi,
        #  and asks again a few times in case the desktop's taskbar takes the screen back)
        self._want_fullscreen = FULLSCREEN
        if (FULLSCREEN):
            for delay in (100, 1000, 3000, 6000):
                window.after(delay, self._goFullscreen)
        else:
            window.geometry("1024x600")
        # escape exits fullscreen for good (handy when testing)
        window.bind("<Escape>", self._leaveFullscreen)
        # we need to know about the timer (7-segment display) to be able to pause/unpause it
        self._timer = None
        # we need to know about the pushbutton to turn off its LED when the program exits
        self._button = None
        # we need to know about the point tracker (7-segment display) to turn it off when the program exits
        self._scoreboard = None
        # called with the typed text when Enter is pressed (laptop mode only)
        self._on_entry = None
        # the window size: a starting guess, replaced by the real size as soon as the window opens
        #  (everything is placed and sized relative to it, so the game fills any screen)
        self._W = 1024 if not FULLSCREEN else min(self.winfo_screenwidth(), 1920)
        self._H = 600 if not FULLSCREEN else min(self.winfo_screenheight(), 1080)
        # every item on the board remembers how to place itself for a given window size
        self._placers = []
        # the race against the 5th grader (how full the bar is, and its label)
        self._race = None
        self._race_label = None
        # everything is drawn on one canvas that stretches to fill the window
        self._canvas = Canvas(self, width=self._W, height=self._H, bg=BOARD, highlightthickness=0)
        self._canvas.pack(fill=BOTH, expand=True)
        self.pack(fill=BOTH, expand=True)
        # when the window size changes (e.g., going fullscreen), everything is re-fit
        self._canvas.bind("<Configure>", self._resized)
        # the chalkboard background and the headline font
        self._tray = self._loadBackground()
        self._title_font = self._pickFont(TITLE_FONTS)
        # setup the initial "boot" GUI
        self.setupBoot()
        print(f"Screen ready: font '{self._title_font}', "
              f"background {'loaded' if self._tray else 'NOT loaded (check the assets folder)'}")

    # makes the window fill the whole screen (covering the taskbar)
    def _goFullscreen(self):
        if (not self._want_fullscreen):
            return
        window = self._window
        window.attributes("-fullscreen", True)
        window.lift()
        # if the window still isn't the full screen size, size it to the screen directly
        window.update_idletasks()
        screen_w, screen_h = window.winfo_screenwidth(), window.winfo_screenheight()
        if (window.winfo_height() < screen_h or window.winfo_width() < screen_w):
            window.geometry(f"{screen_w}x{screen_h}+0+0")

    # leaves fullscreen (the Escape key)
    def _leaveFullscreen(self, event=None):
        self._want_fullscreen = False
        self._window.attributes("-fullscreen", False)

    # the window changed size -> re-fit the background and everything on it
    def _resized(self, event):
        if (abs(event.width - self._W) < 4 and abs(event.height - self._H) < 4):
            return
        self._W, self._H = event.width, event.height
        print(f"Screen size: {self._W}x{self._H}")
        self._tray = self._loadBackground()
        for place in self._placers:
            place()
        self._drawRace()

    # draws the chalkboard background image to fill the window; returns the height of the wooden chalk tray
    def _loadBackground(self):
        self._canvas.delete("bg")
        file = path.join(ASSETS, IMAGES.get("background", ""))
        if (not path.isfile(file)):
            return 0
        try:
            # with Pillow installed, the image is stretched to exactly fit the window
            from PIL import Image, ImageTk
            image = Image.open(file).convert("RGB").resize((self._W, self._H))
            self._bg = ImageTk.PhotoImage(image)
            self._canvas.create_image(0, 0, image=self._bg, anchor=NW, tags="bg")
            tray = int(self._H * 0.067)
        except ImportError:
            # without Pillow, Tkinter's own zoom/subsample stretch the image until it covers the whole window
            #  (any extra is trimmed off the top and sides; it stays pinned to the bottom so the chalk tray shows)
            self._bg = self._coverImage(PhotoImage(file=file), self._W, self._H)
            self._canvas.create_image(self._W // 2, self._H, image=self._bg, anchor=S, tags="bg")
            tray = int(self._bg.height() * 0.067)
        except Exception as e:
            print(f"Background image skipped ({e})")
            return 0
        # keep the background behind everything else
        self._canvas.tag_lower("bg")
        return tray

    # scales a Tkinter image (without Pillow) so it is at least as big as width x height
    #  Tkinter can only zoom (x whole number) and subsample (/ whole number), so the scale is the closest
    #  fraction a/b (small a and b, to keep it fast) that still covers the window
    def _coverImage(self, image, width, height):
        def fraction(needed):
            options = [ (a / b, a, b) for a in range(1, 4) for b in range(1, 5) if a / b >= needed - 0.01 ]
            # the smallest scale that still covers (or zoom x3 if nothing covers)
            return min(options)[1:] if options else (3, 1)
        ax, bx = fraction(width / image.width())
        ay, by = fraction(height / image.height())
        if (ax > 1 or ay > 1):
            image = image.zoom(ax, ay)
        if (bx > 1 or by > 1):
            image = image.subsample(bx, by)
        return image

    # loads an image, scaled to a given height (exactly with Pillow; to the nearest half/whole size without it)
    def _loadImage(self, file, height):
        try:
            from PIL import Image, ImageTk
            image = Image.open(file)
            width = int(image.width * height / image.height)
            return ImageTk.PhotoImage(image.resize((width, height)))
        except ImportError:
            image = PhotoImage(file=file)
            return image.subsample(2) if (image.height() > height * 1.5) else image

    # returns the first installed font from a list of names
    def _pickFont(self, names):
        installed = set(tkfont.families())
        for name in names:
            if (name in installed):
                return name
        return names[-1]

    # a font of a given size, scaled to the window (sizes are designed for a 720-pixel-tall window)
    def _font(self, size, family=None, bold=True):
        # (scale by height, but don't let text get too wide on narrow screens)
        scale = min(self._H / 720, self._W / 1100)
        pixels = max(10, int(size * scale))
        # (negative sizes are in pixels, so text is the same size on any screen)
        return (family or self._title_font, -pixels, "bold" if bold else "normal")

    # the y position just above the wooden chalk tray (for the bottom row)
    def _bottom(self):
        return self._H - self._tray - int(self._H * 0.03)

    # the side margin
    def _pad(self):
        return int(self._W * 0.04)

    # remembers how to place an item, and places it now
    def _place(self, place):
        self._placers.append(place)
        place()

    # draws a piece of chalk text and returns its id (all GUI items are tagged "ui")
    #  pos is a function giving its (x, y) for the current window size; wrap is a fraction of the window width
    def _text(self, pos, size, color=WHITE, anchor=CENTER, family=None, wrap=0, bold=True):
        item = self._canvas.create_text(0, 0, text="", fill=color, anchor=anchor, justify=CENTER, tags="ui")
        def place():
            self._canvas.coords(item, *pos())
            self._canvas.itemconfig(item, font=self._font(size, family, bold), width=wrap * self._W)
        self._place(place)
        return item

    # a wooden on-screen button
    def _woodButton(self, text, command):
        return tkinter.Button(self, text=text, command=command, bg=WOOD, fg=WHITE, activebackground="#7a4a2f",
                              activeforeground=WHITE, relief=FLAT, bd=0, padx=24, pady=8, font=self._font(22))

    # puts a widget (button/text box) on the board at a position given by pos()
    def _widget(self, widget, pos, anchor=CENTER):
        item = self._canvas.create_window(0, 0, window=widget, anchor=anchor, tags="ui")
        self._place(lambda: self._canvas.coords(item, *pos()))
        return item

    # clears the board (except the chalkboard itself)
    def _clear(self):
        self._canvas.delete("ui")
        self._placers = []

    # sets up the LCD "boot" GUI
    def setupBoot(self):
        self._lboot = self._text(lambda: (self._pad(), self._pad()), 24, WHITE, anchor=NW, family=FONT, bold=False)
        self._canvas.itemconfig(self._lboot, justify=LEFT)

    # replaces the boot text
    def setBootText(self, text):
        self._canvas.itemconfig(self._lboot, text=text)

    # adds to the boot text (for the typing animation)
    def addBootText(self, text):
        self.setBootText(self._canvas.itemcget(self._lboot, "text") + text)

    # sets up the game GUI
    def setup(self):
        self._clear()
        c = self._canvas
        # the title line (e.g., "Geography") with a chalk line under it
        self._ltitle = self._text(lambda: (self._W / 2, self._H * 0.10), 36, YELLOW)
        self._lline = c.create_line(0, 0, 0, 0, fill=FADED, tags="ui")
        self._place(lambda: (c.coords(self._lline, self._W * 0.2, self._H * 0.165, self._W * 0.8, self._H * 0.165),
                             c.itemconfig(self._lline, width=max(2, self._H // 300))))
        # the question (or the category menu)
        self._lquestion = self._text(lambda: (self._W / 2, self._H * 0.42), 44, WHITE, wrap=0.86)
        # a big title card in the middle of the board (e.g., "Geography Questions")
        self._lcard = self._text(lambda: (self._W / 2, self._H * 0.45), 84, WHITE, wrap=0.9)
        # what the player has entered on the components
        self._lentry = self._text(lambda: (self._W / 2, self._H * 0.68), 25, FADED, family=FONT)
        # feedback (correct/wrong/invalid code)
        self._lfeedback = self._text(lambda: (self._W / 2, self._H * 0.78), 32, GREEN, wrap=0.9)
        # the race against the 5th grader (bottom left): a label over a chalk bar that fills up
        self._lrace = self._text(lambda: (self._pad(), self._bottom() - self._barHeight() - max(4, self._H // 120)),
                                 23, WHITE, anchor=SW)
        self._rrace_box = c.create_rectangle(0, 0, 0, 0, outline=FADED, tags="ui")
        self._rrace_fill = c.create_rectangle(0, 0, 0, 0, outline="", fill=WHITE, tags="ui")
        self._place(lambda: (c.coords(self._rrace_box, self._pad(), self._bottom() - self._barHeight(), self._W * 0.46, self._bottom()),
                             c.itemconfig(self._rrace_box, width=max(2, self._H // 300))))
        self.setRace(None)
        # the points (bottom right)
        self._lstatus = self._text(lambda: (self._W - self._pad(), self._bottom()), 24, WHITE, anchor=SE)
        # laptop mode: type answers here instead of using the components
        if (not RPi):
            self._eentry = Entry(self, font=self._font(24, FONT, False), justify=CENTER, bg="#1f4230", fg=WHITE,
                                 insertbackground=WHITE, relief=FLAT, width=22)
            self._widget(self._eentry, lambda: (self._W / 2, self._H * 0.68))
            self._eentry.bind("<Return>", self._entry_submitted)
            self._eentry.focus_set()
        if (SHOW_BUTTONS):
            # the pause button (pauses the timer) and the quit button
            self._widget(self._woodButton("Pause", self.pause), lambda: (self._pad(), self._pad()), anchor=NW)
            self._widget(self._woodButton("Quit", self.quit), lambda: (self._W - self._pad(), self._pad()), anchor=NE)

    # the height of the race bar
    def _barHeight(self):
        return max(10, int(self._H * 0.035))

    # sets the text of the main labels (None leaves a label unchanged)
    def show(self, title=None, question=None, entry=None, feedback=None, feedback_color=GREEN, status=None):
        c = self._canvas
        if (title is not None):
            c.itemconfig(self._ltitle, text=title)
        if (question is not None):
            # a new question/menu replaces any title card
            c.itemconfig(self._lcard, text="")
            c.itemconfig(self._lline, state=NORMAL)
            c.itemconfig(self._lquestion, text=question)
        if (entry is not None):
            c.itemconfig(self._lentry, text=entry)
        if (feedback is not None):
            c.itemconfig(self._lfeedback, text=feedback, fill=feedback_color)
        if (status is not None):
            c.itemconfig(self._lstatus, text=status)

    # shows a big title card in the middle of the board (clears everything else)
    def titleCard(self, text, subtitle=""):
        c = self._canvas
        for item in (self._ltitle, self._lquestion, self._lentry):
            c.itemconfig(item, text="")
        self.setRace(None)
        c.itemconfig(self._lcard, text=text)
        c.itemconfig(self._lline, state=HIDDEN)
        c.itemconfig(self._lfeedback, text=subtitle, fill=YELLOW)

    # shows how far along the 5th grader is (0.0 to 1.0), or hides the race (None)
    def setRace(self, fraction, label=None):
        self._race = None if (fraction is None) else max(0.0, min(1.0, fraction))
        self._race_label = label
        self._drawRace()

    # draws the race bar (from the saved fraction and label)
    def _drawRace(self):
        c = self._canvas
        items = [ getattr(self, name, None) for name in ("_lrace", "_rrace_box", "_rrace_fill") ]
        if (None in items or not c.coords(items[1])):
            return
        if (self._race is None):
            for item in items:
                c.itemconfig(item, state=HIDDEN)
            return
        for item in items:
            c.itemconfig(item, state=NORMAL)
        fraction = self._race
        # the chalk turns yellow, then red, as the 5th grader gets close
        color = WHITE if fraction < 0.6 else (YELLOW if fraction < 0.85 else RED)
        label = self._race_label
        if (label is None):
            label = "The 5th grader is answering..." if fraction < 0.75 else "Hurry! The 5th grader is almost done!"
        x1, y1, x2, y2 = c.coords(self._rrace_box)
        c.coords(self._rrace_fill, x1, y1, x1 + (x2 - x1) * fraction, y2)
        c.itemconfig(self._rrace_fill, fill=color)
        c.itemconfig(self._lrace, text=label, fill=color)

    # laptop mode: sets the function that receives typed text
    def setEntryHandler(self, handler):
        self._on_entry = handler

    # laptop mode: Enter was pressed in the text box
    def _entry_submitted(self, event):
        text = self._eentry.get()
        self._eentry.delete(0, END)
        if (self._on_entry):
            self._on_entry(text)

    # lets us pause/unpause the timer (7-segment display)
    def setTimer(self, timer):
        self._timer = timer

    # lets us turn off the pushbutton's RGB LED
    def setButton(self, button):
        self._button = button

    # lets us turn off the 7-segment point tracker
    def setScoreboard(self, scoreboard):
        self._scoreboard = scoreboard

    # pauses the timer
    def pause(self):
        if (self._timer):
            self._timer.pause()

    # setup the conclusion GUI (explosion/defusion)
    def conclusion(self, success=False, points=0, reason=""):
        # clear everything except the chalkboard
        self._clear()
        # the race bar is gone
        self._lrace = self._rrace_box = self._rrace_fill = None
        # the result
        if (success):
            headline, color = "You ARE smarter than a 5th grader!", GREEN
            image_file = IMAGES.get("defused")
        else:
            headline, color = reason, RED
            image_file = IMAGES.get("explode")
        # the conclusion image (skipped if the file is missing); it is re-sized with the window
        image_path = path.join(ASSETS, image_file) if image_file else ""
        if (path.isfile(image_path)):
            item = self._canvas.create_image(0, 0, tags="ui")
            def place():
                self._end_image = self._loadImage(image_path, int(self._H * 0.40))
                self._canvas.itemconfig(item, image=self._end_image)
                self._canvas.coords(item, self._W / 2, self._H * 0.27)
            self._place(place)
        self._canvas.itemconfig(self._text(lambda: (self._W / 2, self._H * 0.58), 40, color, wrap=0.9), text=headline)
        self._canvas.itemconfig(self._text(lambda: (self._W / 2, self._H * 0.68), 30, YELLOW), text=f"Final score: {max(points, 0)}")
        # the retry and quit buttons
        self._widget(self._woodButton("Retry", self.retry), lambda: (self._W * 0.38, self._H * 0.81))
        self._widget(self._woodButton("Quit", self.quit), lambda: (self._W * 0.62, self._H * 0.81))

    # re-attempts the bomb (after an explosion or a successful defusion)
    def retry(self):
        # re-launch the program (and exit this one)
        os.execv(sys.executable, ["python3"] + [sys.argv[0]])
        exit(0)

    # quits the GUI, resetting some components
    def quit(self):
        if (self._timer):
            self._timer.off()
        if (self._scoreboard):
            self._scoreboard.off()
        if (self._button):
            self._button.setColor(None)
        # exit the application
        exit(0)

# plays the bomb's sound effects through the USB speaker
#  if pygame isn't installed, there's no speaker, or a file is missing, that sound is quietly skipped
class SoundBoard:
    def __init__(self, files, enabled=True, effects_volume=1.0):
        # the loaded sounds, by name (e.g., "correct")
        self._sounds = {}
        # pygame's music player (for the looping background music); None if sound is off
        self._music = None
        if (not enabled):
            return
        try:
            import pygame
            pygame.mixer.init()
            self._music = pygame.mixer.music
            for name, file in files.items():
                sound_path = path.join(ASSETS, file)
                if (not path.exists(sound_path)):
                    print(f"Sound file missing (skipped): {file}")
                    continue
                try:
                    self._sounds[name] = pygame.mixer.Sound(sound_path)
                    self._sounds[name].set_volume(effects_volume)
                except Exception as e:
                    print(f"Can't play {file} ({e}) -- try saving it as a .wav or .ogg file")
        except Exception as e:
            print(f"Sound is off ({e})")

    # plays a sound effect by name (sound effects can overlap each other and the music)
    def play(self, name):
        sound = self._sounds.get(name)
        if (sound):
            sound.play()

    # how long a sound effect lasts (in seconds); 0 if it isn't loaded
    def length(self, name):
        sound = self._sounds.get(name)
        return sound.get_length() if sound else 0

    # starts the background music (a file in the assets folder), looping forever
    def playMusic(self, file, volume=0.4):
        music_path = path.join(ASSETS, file) if file else ""
        if (not self._music or not path.exists(music_path)):
            if (self._music and file):
                print(f"Music file missing (skipped): {file}")
            return
        try:
            self._music.load(music_path)
            self._music.set_volume(volume)
            # (-1 = loop forever)
            self._music.play(-1)
        except Exception as e:
            print(f"Can't play the music ({e}) -- try saving it as an .mp3 or .ogg file")

    # fades out the background music over a given time (ms)
    def stopMusic(self, fade=800):
        if (self._music):
            try:
                self._music.fadeout(fade)
            except Exception:
                pass

# template (superclass) for the bomb's components
class PhaseThread(Thread):
    def __init__(self, name, component=None):
        super().__init__(name=name, daemon=True)
        # the electronic component (usually the GPIO pins)
        self._component = component
        # the component's current value
        self._value = None
        # component threads are either running or not
        self._running = False

    # stops the thread
    def stop(self):
        self._running = False

# the 5th grader's race: how long the player has to answer before the 5th grader does
#  (shown as a chalk bar on the LCD; the 7-segment display shows the points instead)
class Timer(PhaseThread):
    def __init__(self, name="Timer"):
        super().__init__(name)
        # the length of the current race and the time left (in seconds)
        self._total = 0
        self._left = 0.0
        # the race waits until a question starts
        self._paused = True
        # did the 5th grader finish first?
        self.expired = False

    # runs the thread
    def run(self):
        self._running = True
        last = monotonic()
        while (self._running):
            now = monotonic()
            if (not self._paused and self._left > 0):
                self._left = max(0.0, self._left - (now - last))
                # the 5th grader finished first
                if (self._left == 0):
                    self.expired = True
                    self._paused = True
            last = now
            sleep(0.05)

    # starts a new race
    def countdown(self, seconds):
        self._total = seconds
        self._left = float(seconds)
        self.expired = False
        self._paused = False

    # the whole seconds left (used for the ticking sound)
    def secondsLeft(self):
        return ceil(self._left)

    # how far along the 5th grader is (0.0 = just started, 1.0 = done)
    def progress(self):
        return (1 - self._left / self._total) if self._total else 0.0

    # stops the race (e.g., while showing feedback)
    def hold(self):
        self._paused = True

    # pauses and unpauses the race (the GUI's Pause button)
    def pause(self):
        self._paused = not self._paused

    # stops the thread
    def off(self):
        self._running = False

# the 7-segment display: the point tracker
class PointsDisplay:
    def __init__(self, component):
        # the 7-segment display (None on a laptop)
        self._component = component

    # shows the points (right-aligned); blink=True makes the display blink (e.g., the final score)
    def show(self, points, blink=False):
        if (self._component):
            self._component.fill(0)
            self._component.print(f"{max(-999, min(9999, points)):>4}")
            self._component.blink_rate = (2 if blink else 0)

    # turns off the 7-segment display
    def off(self):
        if (self._component):
            self._component.blink_rate = 0
            self._component.fill(0)

# the keypad: collects the keys typed for the current answer ("*" clears it)
class Keypad(PhaseThread):
    def __init__(self, component, name="Keypad"):
        super().__init__(name, component)
        self._value = ""

    # runs the thread
    def run(self):
        self._running = True
        while (self._running):
            # process keys when keypad key(s) are pressed
            if (self._component.pressed_keys):
                # debounce: wait until the key is released
                key = ""
                while (self._component.pressed_keys):
                    try:
                        # just grab the first key pressed if more than one were pressed
                        key = self._component.pressed_keys[0]
                    except:
                        pass
                    sleep(0.1)
                # "*" clears what was typed; any other key is added
                if (key == "*"):
                    self._value = ""
                elif (key != ""):
                    self._value += str(key)
            sleep(0.1)

    # clears what was typed (when a new question starts)
    def clear(self):
        self._value = ""

    # returns what has been typed
    def __str__(self):
        return self._value

# the jumper wires: 1 = connected, 0 = disconnected (wire 1 is the leftmost bit)
class Wires(PhaseThread):
    def __init__(self, component, name="Wires"):
        super().__init__(name, component)
        self._value = read_pins(self._component)

    # runs the thread (keeps the state up to date)
    def run(self):
        self._running = True
        while (self._running):
            self._value = read_pins(self._component)
            sleep(0.05)

    def __str__(self):
        return self._value

# the toggle switches: 1 = up/on (toggle 1 is the leftmost bit)
class Toggles(PhaseThread):
    def __init__(self, component, name="Toggles"):
        super().__init__(name, component)
        self._value = read_pins(self._component)

    # runs the thread (keeps the state up to date)
    def run(self):
        self._running = True
        while (self._running):
            self._value = read_pins(self._component)
            sleep(0.05)

    def __str__(self):
        return self._value

# the pushbutton: the "confirm" button; also lights up to show right (green) / wrong (red)
class Button(PhaseThread):
    def __init__(self, component_state, component_rgb, name="Button"):
        super().__init__(name, component_state)
        # the default value is False/Released
        self._value = False
        # has the pushbutton been pressed (and not yet released)?
        self._pressed = False
        # set to True after a full press-and-release; the main program resets it after handling it
        self.clicked = False
        # we need the pushbutton's RGB pins to set its color
        self._rgb = component_rgb

    # runs the thread
    def run(self):
        self._running = True
        while (self._running):
            # get the pushbutton's state
            self._value = self._component.value
            if (self._value):
                self._pressed = True
            # released after being pressed -> one click
            elif (self._pressed):
                self._pressed = False
                self.clicked = True
            sleep(0.05)

    # sets the LED color: "R", "G", "B", or None (off); the RGB pins are active-low
    def setColor(self, color):
        self._rgb[0].value = (color != "R")
        self._rgb[1].value = (color != "G")
        self._rgb[2].value = (color != "B")

    # returns the pushbutton's state as a string
    def __str__(self):
        return "Pressed" if self._value else "Released"

###########################################
# the game (rules only: no hardware or GUI code, so it can be tested anywhere)
###########################################
# game states
MENU = "MENU"           # choosing the next category
QUESTION = "QUESTION"   # answering a question in a category
FINAL = "FINAL"         # the final showdown against the 5th grader
WON = "WON"             # bomb defused
LOST = "LOST"           # bomb exploded

#########
# classes
#########
# one question on the bomb
class Question:
    def __init__(self, category, difficulty, text, answer):
        self.category = category       # e.g., "History"
        self.difficulty = difficulty   # "easy", "medium", "hard" (or "final")
        self.text = text               # the question shown on the screen
        self.answer = answer           # the correct answer choice (a key in the category's choices)

# the result of submitting an answer
class Result:
    def __init__(self, correct, valid, chosen=None, timed_out=False, points_change=0):
        self.correct = correct              # was the answer right?
        self.valid = valid                  # did the entered code match any answer choice?
        self.chosen = chosen                # the answer choice that was entered (None if invalid/timed out)
        self.timed_out = timed_out          # did the 5th grader win (time ran out)?
        self.points_change = points_change  # how many points were gained (+) or lost (-)

# the whole game: categories, questions, points, strikes, and the final round
class QuizGame:
    def __init__(self, categories, start_points=300, points=None, strike_penalty=100,
                 max_wrong_streak=3, final_questions=5, final_to_win=3, final_points=200,
                 invalid_is_strike=False, seed=None):
        self._bank = categories
        self._rng = Random(seed)
        # settings
        self._points_for = points or { "easy": 100, "medium": 200, "hard": 300 }
        self._strike_penalty = strike_penalty
        self._max_wrong_streak = max_wrong_streak
        self._final_questions = final_questions
        self._final_to_win = final_to_win
        self._final_points = final_points
        self._invalid_is_strike = invalid_is_strike
        # progress
        self.points = start_points
        self.wrong_streak = 0
        self.state = MENU
        self.categories_left = list(categories.keys())
        self.category = None            # the category being played
        self.question = None            # the question being asked
        self.lose_reason = ""
        self._category_results = []     # True/False for each answer in the current category
        self._used = set()              # questions already asked (so the final round doesn't repeat them)
        self._final_queue = []
        self.final_number = 0           # which final question we're on (1..5)
        self.final_correct = 0
        self.final_wrong = 0

    # picks a category from the menu (number is 1-based, as shown on screen); returns True if it worked
    def choose_category(self, number):
        if (self.state != MENU or not (1 <= number <= len(self.categories_left))):
            return False
        self.category = self.categories_left.pop(number - 1)
        self._category_results = []
        self._ask("easy")
        self.state = QUESTION
        return True

    # checks an entered answer; entered is a dictionary like {"toggles": "0010", "keypad": "#45", "wires": "11111"}
    def submit(self, entered):
        if (self.state not in (QUESTION, FINAL)):
            return None
        chosen = self._match(entered)
        # the code doesn't match any answer choice
        if (chosen is None and not self._invalid_is_strike):
            return Result(correct=False, valid=False)
        return self._resolve(chosen == self.question.answer, chosen)

    # the question's time ran out (the 5th grader answered first) -> counts as wrong
    def timeout(self):
        if (self.state not in (QUESTION, FINAL)):
            return None
        return self._resolve(False, None, timed_out=True)

    # the categories left, numbered for the menu (e.g., ["1 History", "2 Math"])
    def menu_lines(self):
        return [ f"{i + 1}  {name}" for i, name in enumerate(self.categories_left) ]

    ##########################
    # internal helper methods
    ##########################
    # asks a random unused question of the given difficulty in the current category
    def _ask(self, difficulty):
        options = [ q for q in self._bank[self.category][difficulty] if (self.category, q[0]) not in self._used ]
        text, answer = self._rng.choice(options)
        self._used.add((self.category, text))
        self.question = Question(self.category, difficulty, text, answer)

    # finds the answer choice (in the current question's category) whose code matches what was entered
    def _match(self, entered):
        for choice, code in self._bank[self.question.category]["choices"].items():
            parts = parse_code(code)
            # every part the code uses must match (parts the code doesn't use are ignored)
            if (all(entered.get(part) == value for part, value in parts.items())):
                return choice
        return None

    # applies a right/wrong answer and moves the game along
    def _resolve(self, correct, chosen, timed_out=False):
        change = 0
        if (self.state == FINAL):
            if (correct):
                self.final_correct += 1
                change = self._final_points
            else:
                self.final_wrong += 1
        else:
            self._category_results.append(correct)
            if (correct):
                change = self._points_for[self.question.difficulty]
            else:
                change = -self._strike_penalty
        self.points += change
        self.wrong_streak = 0 if correct else self.wrong_streak + 1
        result = Result(correct, True, chosen, timed_out, change)

        # check for an explosion
        if (self.points < 0):
            self._lose("Your points went below zero!")
        elif (self.wrong_streak >= self._max_wrong_streak):
            self._lose(f"{self._max_wrong_streak} wrong answers in a row!")
        elif (self.state == FINAL):
            self._next_final()
        else:
            self._next_in_category()
        return result

    # after a category question: ask medium, then hard only if something was missed, then back to the menu
    def _next_in_category(self):
        answered = len(self._category_results)
        if (answered == 1):
            self._ask("medium")
        elif (answered == 2 and not all(self._category_results)):
            self._ask("hard")
        else:
            # category finished
            self.category = None
            self.question = None
            if (self.categories_left):
                self.state = MENU
            else:
                self._start_final()

    # sets up the final showdown: one question from each category that hasn't been asked yet
    #  (if a category has none left, one of its asked questions is repeated)
    def _start_final(self):
        self._final_queue = []
        for cat_name, cat in self._bank.items():
            unused, used = [], []
            # (the "final" questions are only ever asked here, in the final showdown)
            for level in ("easy", "medium", "hard", "final"):
                for text, answer in cat.get(level, []):
                    question = Question(cat_name, "final", text, answer)
                    (used if (cat_name, text) in self._used else unused).append(question)
            self._final_queue.append(self._rng.choice(unused or used))
        # mix up the order of the categories
        self._rng.shuffle(self._final_queue)
        self.state = FINAL
        self._next_final()

    # moves to the next final question (or ends the game)
    def _next_final(self):
        # not enough right answers left possible -> lose
        if (self.final_wrong > self._final_questions - self._final_to_win):
            self._lose("The 5th grader won the final showdown!")
        elif (self._final_queue):
            self.question = self._final_queue.pop(0)
            self._used.add((self.question.category, self.question.text))
            self.final_number += 1
        elif (self.final_correct >= self._final_to_win):
            self.state = WON
            self.question = None
        else:
            self._lose("The 5th grader won the final showdown!")

    def _lose(self, reason):
        self.state = LOST
        self.lose_reason = reason
        self.question = None

