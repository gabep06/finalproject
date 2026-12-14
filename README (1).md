# Defuse the Bomb: Are You Smarter Than a 5th Grader?

A CSC 102 (The Science of Computing) project at The University of Tampa.

**Team:** Kanen Lacasse, Rylan Heidel, Gabe Pereira, James Bak

Our Raspberry Pi "bomb" is a trivia game show. Answer questions in five subjects, beat the 5th grader to each answer, and win the final showdown to defuse the bomb. Run out of points or miss three in a row, and it explodes.

## How to play

1. Press the button to start, then press **1–5** on the keypad to pick a subject: Math, History, Science, Memes or Geography.
2. Read the question on the screen and find the answer in the manual. Every answer has a code.
3. Enter the code on the bomb:
   - **Switches:** 4 digits, left to right (1 = up, 0 = down)
   - **Keypad:** `#` and two digits (`*` clears a mistake)
   - **Wires:** connect or disconnect each of the 5 wires
4. Press the button to confirm.

Answer before the 5th grader's chalk bar fills up.

### Rules

| | |
|---|---|
| Starting points | 300 (shown on the 7-segment display) |
| Correct answer | +100 easy, +200 medium, +300 hard |
| Strike (wrong answer or too slow) | −100 |
| Explodes | Points below 0, or 3 wrong answers in a row |

Each subject asks an easy and a medium question. Miss one, and you also get a hard question. After all five subjects comes the **final showdown**: one new question from each subject. Get 4 of the 5 right to defuse the bomb.

## Running it

### On the Raspberry Pi (the bomb)

1. Put `bomb.py`, `bomb_phases.py`, `bomb_configs.py` and the `assets` folder together in one folder.
2. Make sure `bomb_configs.py` says `RPi = True`.
3. Plug in the USB speaker and run:
   ```
   python3 bomb.py
   ```

### On a laptop (testing without the bomb)

1. In `bomb_configs.py`, set `RPi = False`.
2. Run `python3 bomb.py`. Install `pygame` for sound.
3. Type a subject's number and press Enter. For answers, type the full code, like `1010 #33 W:00110`, and press Enter.
4. Press **Escape** to leave fullscreen.

## Files

| File | What it holds |
|---|---|
| `bomb.py` | The main program: the `Bomb` class connects the hardware, the game and the screen |
| `bomb_phases.py` | The classes: the chalkboard screen (`Lcd`), the components (`Keypad`, `Toggles`, `Wires`, `Button`, `Timer`), sounds (`SoundBoard`) and the game rules (`QuizGame`) |
| `bomb_configs.py` | Settings, hardware pins, and the question bank with every answer code |
| `assets/` | The chalkboard and end-screen images, and the sound effects and music |

## Changing the game

Everything you'd want to change is in `bomb_configs.py`:

- **Questions and answer codes:** the `QUESTION BANK` section. Each subject has its answer `"choices"` (with codes) and its `"easy"`, `"medium"`, `"hard"` and `"final"` questions. Codes must match the manual exactly.
- **5th grader speed:** `QUESTION_TIMES` (seconds, one picked at random per question)
- **Points and strikes:** `START_POINTS`, `POINTS`, `STRIKE_PENALTY`, `MAX_WRONG_STREAK`
- **Final round:** `FINAL_TO_WIN`
- **Sound:** `MUSIC`, `MUSIC_VOLUME`, `SOUNDS`

After editing the questions, check them for mistakes (with `RPi = False`):
```
python3 bomb_configs.py
```

## Troubleshooting

| Problem | Fix |
|---|---|
| `No I2C device at address: 0x70` | The 7-segment display isn't connected. Check its 4 wires; `i2cdetect -y 1` should show `70`. |
| A correct answer says "isn't one of the answer choices" | Check the `Switches … Keypad … Wires …` line on screen matches what you set. A part may be read in reverse order. |
| No sound | Check the speaker and that `pygame` is installed. The terminal says which sound file is missing. |
| `DEBUG = True` | Prints each correct answer code to the terminal, which is useful for testing. |

## Credits

Built on the starter code provided by our CSC 102 instructor. We used an AI assistant (Claude) to help write and debug parts of the code.
