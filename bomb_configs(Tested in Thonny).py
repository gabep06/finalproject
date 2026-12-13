#################################
# CSC 102 Defuse the Bomb Project
# Configuration file
# Team: Kanen Lacasse, Rylan Heidel, Gabe Pereira, James Bak
#################################

# constants
DEBUG = False        # debug mode?
RPi = True           # is this running on the RPi?
ANIMATE = True       # animate the LCD text?
SHOW_BUTTONS = False # show the Pause and Quit buttons on the main LCD GUI?
FULLSCREEN = True    # fill the whole screen? (set False to test in a normal window)

# imports
if (RPi):
    import board
    from adafruit_ht16k33.segments import Seg7x4
    from digitalio import DigitalInOut, Direction, Pull
    from adafruit_matrixkeypad import Matrix_Keypad

#################################
# setup the electronic components
#################################
# 7-segment display
# 4 pins: 5V(+), GND(-), SDA, SCL
#         ----------7SEG---------
if (RPi):
    i2c = board.I2C()
    component_7seg = Seg7x4(i2c)
    # set the 7-segment display brightness (0 -> dimmest; 1 -> brightest)
    component_7seg.brightness = 0.5

# keypad
# 8 pins: 10, 9, 11, 5, 6, 13, 19, NA
#         -----------KEYPAD----------
if (RPi):
    # the pins
    keypad_cols = [DigitalInOut(i) for i in (board.D10, board.D9, board.D11)]
    keypad_rows = [DigitalInOut(i) for i in (board.D5, board.D6, board.D13, board.D19)]
    # the keys
    keypad_keys = ((1, 2, 3), (4, 5, 6), (7, 8, 9), ("*", 0, "#"))

    component_keypad = Matrix_Keypad(keypad_rows, keypad_cols, keypad_keys)

# jumper wires
# 10 pins: 14, 15, 18, 23, 24, 3V3, 3V3, 3V3, 3V3, 3V3
#          -------JUMP1------  ---------JUMP2---------
# the jumper wire pins
if (RPi):
    # the pins
    component_wires = [DigitalInOut(i) for i in (board.D14, board.D15, board.D18, board.D23, board.D24)]
    for pin in component_wires:
        # pins are input and pulled down
        pin.direction = Direction.INPUT
        pin.pull = Pull.DOWN

# pushbutton
# 6 pins: 4, 17, 27, 22, 3V3, 3V3
#         -BUT1- -BUT2-  --BUT3--
if (RPi):
    # the state pin (state pin is input and pulled down)
    component_button_state = DigitalInOut(board.D4)
    component_button_state.direction = Direction.INPUT
    component_button_state.pull = Pull.DOWN
    # the RGB pins
    component_button_RGB = [DigitalInOut(i) for i in (board.D17, board.D27, board.D22)]
    for pin in component_button_RGB:
        # RGB pins are output
        pin.direction = Direction.OUTPUT
        pin.value = True

# toggle switches
# 3x3 pins: 12, 16, 20, 21, 3V3, 3V3, 3V3, 3V3, GND, GND, GND, GND
#           -TOG1-  -TOG2-  --TOG3--  --TOG4--  --TOG5--  --TOG6--
if (RPi):
    # the pins
    component_toggles = [DigitalInOut(i) for i in (board.D12, board.D16, board.D20, board.D21)]
    for pin in component_toggles:
        # pins are input and pulled down
        pin.direction = Direction.INPUT
        pin.pull = Pull.DOWN

###########################
# game settings (tweak these)
###########################
START_POINTS = 300                                       # points at the start (below 0 -> the bomb explodes)
POINTS = { "easy": 100, "medium": 200, "hard": 300 }     # points for a correct answer, by difficulty
STRIKE_PENALTY = 100                                     # points lost for a wrong answer (a strike)
MAX_WRONG_STREAK = 3                                     # this many wrong answers in a row -> the bomb explodes
# how many seconds the 5th grader takes to answer, by difficulty
#  each question picks one of these at random, so the 5th grader's speed changes from question to question
#  (harder questions = a faster 5th grader; remember players need time to set the switches, keypad AND wires)
QUESTION_TIMES = { "easy":   [50, 55, 60],
                   "medium": [40, 45, 50],
                   "hard":   [40, 45, 50],
                   "final":  [30, 35, 40] }              # the final showdown
FINAL_QUESTIONS = 5                                      # questions in the final showdown (one per category)
FINAL_TO_WIN = 4                                         # correct final answers needed to defuse the bomb
FINAL_POINTS = 200                                       # points for each correct final answer
INVALID_CODE_IS_STRIKE = False                           # does a code that matches no answer choice count as wrong?
FEEDBACK_TIME = 2500                                     # how long (ms) "Correct!"/"Wrong!" stays on screen
TITLE_CARD_TIME = 2000                                   # how long (ms) a title card ("Math Questions") stays on screen

######################################
# sounds and images (tweak these too)
######################################
# the files live in the "assets" folder next to this file; a missing file is simply skipped
from os import path
ASSETS = path.join(path.dirname(path.abspath(__file__)), "assets")
SOUND_ON = True     # play sounds? (needs pygame and the USB speaker)
MUSIC = "background_music.ogg"  # the background music (Mii Channel theme), looped during the game ("" = no music)
MUSIC_VOLUME = 0.5             # background music volume (0.0 to 1.0): quieter so the effects stand out
EFFECTS_VOLUME = 1.0            # sound effect volume (0.0 to 1.0)
TICK_FROM = 10      # the clock ticks every second during the last this-many seconds of a question
SOUNDS = { "intro": "intro_voice.wav",  # the announcer on the start screen ("Are you smarter than a 5th grader?")
           "start": "start.wav",        # the start screen (only if there's no intro voice)
           "tick": "tick.wav",          # the last seconds of a question
           "correct": "crowd_cheer.wav",  # a correct answer (crowd cheering)
           "wrong": "crowd_aww.wav",      # a wrong answer or the 5th grader answering first (crowd "aww")
           "explode": "explode.wav",    # the bomb explodes
           "defused": "defused.wav" }   # the bomb is defused
IMAGES = { "background": "chalkboard.png",  # the chalkboard behind every screen
           "explode": "explode.png",    # shown on the conclusion screen when the bomb explodes
           "defused": "defused.png" }   # shown on the conclusion screen when the bomb is defused

# set the bomb's LCD bootup text
boot_text = f"Booting...\n\x00\x00"\
            f"*Kernel v3.1.4-159 loaded.\n"\
            f"Initializing subsystems...\n\x00"\
            f"*System model: 102BOMBv5.0 (5th Grade Edition)\n"\
            f"Loading curriculum: Math, History, Science, Memes, Geography...\n\x00"\
            f"*Waking up the 5th grader...\n\x00"\
            f"Are you smarter than a 5th grader?\x00"

###########################################
# QUESTION BANK ("Are You Smarter Than a 5th Grader?")
###########################################
# Each category has:
#   "choices" -> every answer choice printed in the manual for that category, mapped to its answer code
#   "easy", "medium", "hard" -> questions as ("question", "correct answer")
#     (if a level has 2 questions, one is picked at random each game)
#   "final" -> (optional) questions saved for the final showdown only; they are never asked during the category
#   The final showdown asks one question from each category, picked from the ones not asked yet
#   (the "final" question, plus the hard question if the player got easy and medium right and never saw it).
#
# ANSWER CODES (these MUST match the manual exactly)
#   "0010 #45 W:11011" -> toggles 0010 (1 = up/on), type #45 on the keypad,
#                         wires 11011 (1 = Connect, 0 = Disconnect; wire 1 is leftmost), then press the button
#   The W: part is optional: if a code has no W: part, the wires are ignored for that answer.
#   Codes must be unique within a category (the same code can be reused in a different category).
#   Every correct answer MUST appear in its category's "choices".
# Run "python3 bomb_configs.py" (with RPi = False on a laptop) to check the bank and print the manual tables.

HISTORY = {
    "choices": {
        "Lynden B. Johnson": "0010 #45 W:11011",
        "Thomas Jefferson": "0100 #34 W:00101",
        "George Washington": "1111 #25 W:11110",
        "James Madison": "1010 #33 W:01101",
        "James Monroe": "1011 #21 W:10110",
        "Thomas Edison": "1100 #41 W:10010",
        "Nikola Tesla": "0011 #21 W:01100",
        "Benjamin Franklin": "0111 #13 W:11010",
        "Albert Einstein": "1100 #15 W:00110",
        "1901": "1011 #18 W:11001",
        "1861": "1101 #68 W:01011",
        "1812": "0110 #80 W:10101",
        "1776": "1101 #91 W:00100",
    },
    "easy": [
        ("Who was the third president of the United States?", "Thomas Jefferson"),
    ],
    "medium": [
        ("Who discovered electricity?", "Benjamin Franklin"),
    ],
    "hard": [
        ("What year did the American Civil War start?", "1861"),
    ],
    "final": [
        ("Who invented the light bulb?", "Thomas Edison"),
    ],
}

MATH = {
    "choices": {
        "270": "0010 #45 W:10101",
        "360": "1100 #41 W:01010",
        "100": "0100 #34 W:11001",
        "180": "1010 #33 W:00110",
        "40": "0111 #13 W:10011",
        "27": "0011 #21 W:01101",
        "60": "0110 #80 W:11100",
        "90": "1011 #18 W:00011",
        "135": "1101 #68 W:10110",
        "120": "0101 #56 W:01001",
        "150": "1110 #72 W:11010",
        "115": "1001 #29 W:01110",
    },
    "easy": [
        ("What's the sum of the angles in a triangle?", "180"),
    ],
    "medium": [
        ("What is 25% of 240?", "60"),
    ],
    "hard": [
        ("If a train travels 60 miles per hour for 2.5 hours, how many miles does it travel?", "150"),
    ],
    "final": [
        ("How many degrees are in a right angle?", "90"),
    ],
}

SCIENCE = {
    "choices": {
        "Respiration": "1100 #41 W:01010",
        "Photosynthesis": "0010 #45 W:10101",
        "Digestion": "0100 #34 W:11001",
        "Fermentation": "1010 #33 W:00110",
        "Jupiter": "0111 #13 W:10011",
        "Saturn": "0011 #21 W:01101",
        "Neptune": "0110 #80 W:11100",
        "Uranus": "1011 #18 W:00011",
        "Oxygen": "1101 #68 W:10110",
        "Carbon Dioxide": "0101 #56 W:01001",
        "Nitrogen": "1101 #72 W:11010",
        "Hydrogen": "1001 #29 W:01110",
    },
    "easy": [
        ("What process do plants use to make their own food?", "Photosynthesis"),
    ],
    "medium": [
        ("What gas do humans breathe in that their bodies need to survive?", "Oxygen"),
    ],
    "hard": [
        ("What is the largest planet in our solar system?", "Jupiter"),
    ],
    "final": [
        ("Which planet is famous for its rings?", "Saturn"),
    ],
}

# NOTE: the manual's Meme page doesn't have codes yet -> these codes must be added to the manual
MEME = {
    "choices": {
        "50/50": "1010 #29 W:01101",
        "1 in 137,500": "0001 #19 W:11011",
        "100%": "0011 #56 W:10011",
        "1 in 47,500": "0001 #74 W:00111",
        "Joseph J. Bartolozzi": "0001 #21 W:01110",
        "Mateo O. Algo": "1101 #18 W:01000",
        "Case O. Baker": "0010 #80 W:01110",
        "Darren Watkins Jr.": "0001 #82 W:00100",
        "Brr Brr Patapim": "0111 #90 W:10101",
        "Bombardino Crocodrilo": "0001 #83 W:10011",
        "Trippi Troppi": "1100 #16 W:01000",
        "Ballerina Cappucina": "0001 #81 W:11100",
        "Jackass": "0100 #47 W:01110",
        "Clanker": "0100 #79 W:00100",
        "Artificial idiot": "1001 #81 W:11011",
        "Yilong Ma": "0101 #23 W:10011",
    },
    "easy": [
        ("What are the odds of finding the pirate token?", "50/50"),
    ],
    "medium": [
        ("Who survived the Jupiter mission in 2011?", "Case O. Baker"),
    ],
    "hard": [
        ("Who does Tung Tung Sahur most commonly have run-ins with?", "Brr Brr Patapim"),
    ],
    "final": [
        ("What is a common slur for AI?", "Clanker"),
    ],
}

GEOGRAPHY = {
    "choices": {
        "Antarctica": "1001 #47 W:10110",
        "Australia": "0100 #24 W:01001",
        "California": "1110 #63 W:11100",
        "Florida": "0010 #07 W:00101",
        "Alaska": "1010 #85 W:10001",
        "Hawaii": "0101 #52 W:01110",
        "New Mexico": "1000 #33 W:11000",
        "Mexico": "0001 #72 W:00011",
        "North America": "1111 #96 W:10111",
        "Africa": "0000 #59 W:01010",
        "Pacific Ocean": "0111 #88 W:11011",
        "Atlantic Ocean": "0011 #76 W:00111",
        "Gulf of America": "0100 #67 W:10101",
    },
    "easy": [
        ("Where are the majority of dinosaur bones found?", "North America"),
    ],
    "medium": [
        ("Which U.S. state has the largest coastline?", "Alaska"),
    ],
    "hard": [
        ("Where is Mount Erebus?", "Antarctica"),
    ],
    "final": [
        ("Where is the Tamu Massif located?", "Pacific Ocean"),
    ],
}

# the categories, in the order they are listed on the category menu
CATEGORIES = {
    "Math": MATH,
    "History": HISTORY,
    "Science": SCIENCE,
    "Memes": MEME,
    "Geography": GEOGRAPHY,
}

####################
# question functions
####################
# turns an answer code string (e.g., "0010 #45 W:11011") into a dictionary of its parts
def parse_code(code):
    parts = {}
    for piece in code.split():
        if (piece.startswith("#")):
            parts["keypad"] = piece
        elif (piece.upper().startswith("W:")):
            bits = piece[2:]
            if (len(bits) != 5 or set(bits) - set("01")):
                raise ValueError(f"bad wires part '{piece}' (needs 5 ones/zeros)")
            parts["wires"] = bits
        elif (len(piece) == 4 and not set(piece) - set("01")):
            parts["toggles"] = piece
        else:
            raise ValueError(f"don't understand '{piece}'")
    if (not parts):
        raise ValueError("empty code")
    return parts

# checks the question bank for mistakes; returns a list of problems (empty if everything is fine)
def check_bank(categories=CATEGORIES):
    problems = []
    for cat_name, cat in categories.items():
        seen_codes = {}
        for choice, code in cat["choices"].items():
            # every code must be readable
            try:
                parse_code(code)
            except ValueError as e:
                problems.append(f"{cat_name} / {choice}: {e}")
            # every code must be unique within its category
            if (code in seen_codes):
                problems.append(f"{cat_name} / {choice}: code {code} is also used by {seen_codes[code]}")
            seen_codes[code] = choice
        for level in ("easy", "medium", "hard", "final"):
            if (level != "final" and len(cat.get(level, [])) == 0):
                problems.append(f"{cat_name}: no {level} questions")
            for question, answer in cat.get(level, []):
                if (answer not in cat["choices"]):
                    problems.append(f"{cat_name}: answer '{answer}' is not in the choices")
    return problems

# prints the answer tables in the manual's format
def print_manual_tables(categories=CATEGORIES):
    for cat_name, cat in categories.items():
        print(f"\n{cat_name}")
        for choice, code in cat["choices"].items():
            parts = parse_code(code)
            print(f"{choice} -")
            print(f"  {parts.get('toggles', '')}")
            print(f"  {parts.get('keypad', '')}")
            if ("wires" in parts):
                print("  " + "  ".join(f"Wire {i + 1}: {'Connect' if b == '1' else 'Disconnect'}" for i, b in enumerate(parts["wires"])))
            print("  Confirm")

# running this file directly checks the bank and prints the manual tables
if (__name__ == "__main__"):
    problems = check_bank()
    if (problems):
        print("PROBLEMS FOUND:")
        for p in problems:
            print("  " + p)
    else:
        print("Question bank OK.")
    print_manual_tables()


