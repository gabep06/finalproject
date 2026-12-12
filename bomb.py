#################################
# CSC 102 Defuse the Bomb Project
# Main program
# Team: Kanen Lacasse, Rylan Heidel, Gabe Pereira, James Bak
#################################

# import the configs
from bomb_configs import *
# import the phases
from bomb_phases import *
# other imports
from random import choice

#########
# screen modes 
#########
START = "START"         # waiting for the player to begin
PLAY = "PLAY"           # choosing a category or answering a question
FEEDBACK = "FEEDBACK"   # showing "Correct!"/"Wrong!" for a moment
OVER = "OVER"           # the game has ended

#########
# classes
#########
# runs the bomb: reads the components, gives answers to the game, and updates the screen
class Bomb:
    def __init__(self,gui):
        self._gui = gui
        self._game = QuizGame(CATEGORIES, start_points = START_POINTS, points = POINTS, strike_penalty = STRIKE_PENALTY, 
                             max_wrong_streak = MAX_WRONG_STREAK, final_questions=FINAL_QUESTIONS, final_to_win=FINAL_TO_WIN, 
                             final_points=FINAL_POINTS, invalid_is_strike=INVALID_CODE_IS_STRIKE)        
        self._mode = START
        # the components
        self._timer = Timer()
        self._points = PointsDisplay(component_7seg if RPi else None)
        self._keypad = Keypad(component_keypad) if RPI else None
        self._toggles = Toggles(component_toggles) if RPi else None
        self._wires = Wires(component_wires) if RPi else None
        self._button = Button(component_button_state, component_button_RGB) if RPi else None
        # give the GUI access to the timer, button, and point tracker 
        self._gui.setButton(self._button)
        self._gui.setScoreboard(self._points)
        # laptop mode: typed text comes to us
        self._gui.setEntryHandler(self._typed)
        # the sound effects
        self._sound = SoundBoard(SOUNDS, SOUND_ON, EFFECTS_VOLUME)
        # the last second the clock ticked on (so each second ticks only once)
        self._last_tick = None
        # has the "Final Showdown" title card been shown yet?
        self._final_card_shown = False

    # starts the component threads and shows the start screen
    def start(self):
        for component in (self._timer, self._keypad, self._toggles, self._wires, self._button):
            if (component):
                component.start()
            self._led("B")
            how = "Press the button" if RPi else "Press Enter"
            self._gui.show(title= "Are You Smarter Than a 5th Grader?", 
                            question=f"Five subjects.\nOne 5th grader.\nOne bomb.",
                            feedback=f"{how} to begin!", feedback_color=YELLOW,
                            status=self._status())
            self._points.show(self._game.points)

    # intro voice and theme song 
    intro = self._sound.length("intro")
    if (intro):
        self._sound.play("intro")
        self._gui.after(int(intro * 1000) + 300, self._sound.playMusic, MUSIC, MUSIC_VOLUME)
    else:
        self._sound.play("start")
        self.sound.playMusic(MUSIC,MUSIC_VOLUME)
    self._poll()


############
# screen
############
# shows the category menu
def _show_menu(self):
    self._mode = PLAY
    self._timer.hold()
    if (self._keypad):
        self._keypad.clear()
    how = "Press its number on the keypad" if RPi else "Type its number and press Enter"
    self._gui.show(title="Pick a Subject",
                   question = "\n".join(self._game.menu_lines()),
                   entry = "", feedback = how, feedback_color=YELLOW, status=self._status())
    self._gui.setRace(None)

# shows current question and starts competition against 5th grader
def _show_question(self):
    self._mode = PLAY
    question = game.question
    if (game.state == FINAL):
        title = "Final Showdown"
    else:
        title = question.category
    if (self._keypad):
           self._keypad.clear()
        self._gui.show(title=title, question=question.text, entry=self._entry_text(), feedback="", status=self._status())
        # the 5th grader's time for this question: picked at random from the times for its difficulty
        seconds = choice(QUESTION_TIMES[question.difficulty])
        self._timer.countdown(seconds)
        self._gui.setRace(0.0)
        self._led("B")
        if (DEBUG):
            print(f"[DEBUG] {question.answer}: {CATEGORIES[question.category]['choices'][question.answer]}")
#shows if answer was right or wrong, then moves on
def _show_result(self, result):
    # the code didn't match any answer choice -> let them try again (the clock keeps running)
    if (not result.valid):
        self._gui.show(feedback="That code isn't one of the answer choices. Try again!", feedback_color=YELLOW)
        if (self._keypad):
            self._keypad.clear()
        return
            self._mode = FEEDBACK
    self._timer.hold()
    if (result.correct):
        text, color = f"Correct!  \u2022  {result.points_change:+} points", GREEN
        self._led("G")
        self._sound.play("correct")
    else:
        reason = "Too slow! The 5th grader beat you." if result.timed_out else f"Wrong! You answered {result.chosen}"
        change = f"  \u2022  {result.points_change:+} points" if result.points_change else ""
        text, color = f"{reason}{change}", RED
        self._led("R")
        self._sound.play("wrong")
    self._gui.show(feedback=text, feedback_color=color, status=self._status())
    self._points.show(self._game.points)
    if (result.timed_out):
        self._gui.setRace(1.0, "The 5th grader answered first!")
    self._gui.after(FEEDBACK_TIME, self._next_screen)

# goes to whatever comes next: the menu, another question, or the end
def _next_screen(self):
    state = self._game.state
    if (state in (WON, LOST)):
        self._finish()
    elif (state == MENU):
        self._show_menu()
    elif (state == FINAL and self._game.final_number == 1 and not self._final_card_shown):
        # the first final question gets its own title card
        self._final_card_shown = True
        self._title_card("Final Showdown", f"Beat the 5th grader: get {FINAL_TO_WIN} of {FINAL_QUESTIONS} right!")
    else:
        self._show_question()
# ends the game
def _finish(self):
    self._mode = OVER
    self._timer.off()
    # the final score blinks on the 7-segment display
    self._points.show(self._game.points, blink=True)
    self._led(None)
    won = (self._game.state == WON)
    # the music fades out, then the explosion/victory sound plays
    self._sound.stopMusic()
    self._sound.play("defused" if won else "explode")
    self._gui.after(100, self._gui.conclusion, won, self._game.points, self._game.lose_reason))

#########################
# input
#########################
# checks the components every 100 ms
def _poll(self):
        if (self._mode == OVER):
            return
        clicked = False
        if (self._button and self._button.clicked):
            self._button.clicked = False
            clicked = True
            
        if (self._mode == START):
            if (clicked):
                self._show_menu()
        elif (self._mode == PLAY):
            if (self._game.state == MENU):
                # a number pressed on the keypad picks a category
                typed = str(self._keypad) if self._keypad else ""
                if (typed):
                    self._keypad.clear()
                    if (typed[-1].isdigit()):
                        self._choose(int(typed[-1]))
             else:
                # keep the screen up to date with what's entered
                self._gui.show(entry=self._entry_text())
                if (self._mode == PLAY and not self._timer.expired):
                    self._gui.setRace(self._timer.progress())
                # tick once per second during the last few seconds
                seconds = self._timer.secondsLeft()
                if (0 < seconds <= TICK_FROM and seconds != self._last_tick):
                    self._sound.play("tick")
                self._last_tick = seconds
                if (clicked):
                    self._submit(self._read_components())
                elif (self._timer.expired):
                    self._show_result(self._game.timeout())
                    
        self._gui.after(100, self._poll)

# allows to test game in laptop: typing text into the box
def _typed(self, text):
    text = text.strip()
    if (self._mode == START):
        self._show_menu()
    elif (self._mode == PLAY):
        if (self._game.state == MENU):
            if (text.isdigit()):
                self._choose(int(text))
        else:
            try:
                self._submit(parse_code(text))
            except ValueError:
                self._gui.show(feedback="Type a code like: 0010 #45", feedback_color=YELLOW)

# picks a category from the menu (shows its title card first, like "Geography Questions")
def _choose(self, number):
    if (self._game.choose_category(number)):
        self._title_card(f"{self._game.category} Questions", "Get ready...")

# shows title card, then the next question
def _title_card(self, text, subtitle = ""):
    self._mode = FEEDBACK
    self._timer.hold()
    self._gui.titleCard(text, subtitle)
    self._gui.after(TITLE_CARD_TIME, self._show_question)

# gives answer to the game
def _submit(self, entered):
    result = self._game.submit(entered)
    if (result):
        self._show_result(result)

# reads the components into an answer 
def _read_components(self):
    return { "toggles":str(self._toggles), "keypad": str(self._keypad), "wires": str(self._wires) }


#########
# helpers
#########
# shows what the player has entered so far
def _entry_text(self):
    if (not RPi):
        return ""
    return f"Switches {self._toggles}    Keypad {str(self._keypad) or '-'}
    
# status line
def _status(self):
    return f"Points: {self._games.points}     /u2022    Strikes in a row: {self._game.wrong_streak}/{MAX_WRONG_STREAK}"

# sets the buttons LED color 
def _led(self, color):
    if (self._button):
        self._boton.setColor(color)


            






                         

                             
###########
# functions
###########
# generates the bootup sequence on the LCD
def bootup(n=0):
    # if we're not animating (or we're at the end of the bootup text)
    if (not ANIMATE or n == len(boot_text)):
        # if we're not animating, render the entire text at once (and don't process \x00)
        if (not ANIMATE):
            gui._lscroll["text"] = boot_text.replace("\x00", "")
        # configure the remaining GUI widgets
        gui.setup()
        # setup the phase threads, execute them, and check their statuses
        if (RPi):
            setup_phases()
            check_phases()
    # if we're animating
    else:
        # add the next character (but don't render \x00 since it specifies a longer pause)
        if (boot_text[n] != "\x00"):
            gui._lscroll["text"] += boot_text[n]

        # scroll the next character after a slight delay (\x00 is a longer delay)
        gui.after(25 if boot_text[n] != "\x00" else 750, bootup, n + 1)

# sets up the phase threads
def setup_phases():
    global timer, keypad, wires, button, toggles
    
    # setup the timer thread
    timer = Timer(component_7seg, COUNTDOWN)
    # bind the 7-segment display to the LCD GUI so that it can be paused/unpaused from the GUI
    gui.setTimer(timer)
    # setup the keypad thread
    keypad = Keypad(component_keypad, keypad_target)
    # setup the jumper wires thread
    wires = Wires(component_wires, wires_target)
    # setup the pushbutton thread
    button = Button(component_button_state, component_button_RGB, button_target, button_color, timer)
    # bind the pushbutton to the LCD GUI so that its LED can be turned off when we quit
    gui.setButton(button)
    # setup the toggle switches thread
    toggles = Toggles(component_toggles, toggles_target)

    # start the phase threads
    timer.start()
    keypad.start()
    wires.start()
    button.start()
    toggles.start()

# checks the phase threads
def check_phases():
    global active_phases
    
    # check the timer
    if (timer._running):
        # update the GUI
        gui._ltimer["text"] = f"Time left: {timer}"
    else:
        # the countdown has expired -> explode!
        # turn off the bomb and render the conclusion GUI
        turn_off()
        gui.after(100, gui.conclusion, False)
        # don't check any more phases
        return
    # check the keypad
    if (keypad._running):
        # update the GUI
        gui._lkeypad["text"] = f"Combination: {keypad}"
        # the phase is defused -> stop the thread
        if (keypad._defused):
            keypad._running = False
            active_phases -= 1
        # the phase has failed -> strike
        elif (keypad._failed):
            strike()
            # reset the keypad
            keypad._failed = False
            keypad._value = ""
    # check the wires
    if (wires._running):
        # update the GUI
        gui._lwires["text"] = f"Wires: {wires}"
        # the phase is defused -> stop the thread
        if (wires._defused):
            wires._running = False
            active_phases -= 1
        # the phase has failed -> strike
        elif (wires._failed):
            strike()
            # reset the wires
            wires._failed = False
    # check the button
    if (button._running):
        # update the GUI
        gui._lbutton["text"] = f"Button: {button}"
        # the phase is defused -> stop the thread
        if (button._defused):
            button._running = False
            active_phases -= 1
        # the phase has failed -> strike
        elif (button._failed):
            strike()
            # reset the button
            button._failed = False
    # check the toggles
    if (toggles._running):
        # update the GUI
        gui._ltoggles["text"] = f"Toggles: {toggles}"
        # the phase is defused -> stop the thread
        if (toggles._defused):
            toggles._running = False
            active_phases -= 1
        # the phase has failed -> strike
        elif (toggles._failed):
            strike()
            # reset the toggles
            toggles._failed = False

    # note the strikes on the GUI
    gui._lstrikes["text"] = f"Strikes left: {strikes_left}"
    # too many strikes -> explode!
    if (strikes_left == 0):
        # turn off the bomb and render the conclusion GUI
        turn_off()
        gui.after(1000, gui.conclusion, False)
        # stop checking phases
        return

    # the bomb has been successfully defused!
    if (active_phases == 0):
        # turn off the bomb and render the conclusion GUI
        turn_off()
        gui.after(100, gui.conclusion, True)
        # stop checking phases
        return

    # check the phases again after a slight delay
    gui.after(100, check_phases)

# handles a strike
def strike():
    global strikes_left
    
    # note the strike
    strikes_left -= 1

# turns off the bomb
def turn_off():
    # stop all threads
    timer._running = False
    keypad._running = False
    wires._running = False
    button._running = False
    toggles._running = False

    # turn off the 7-segment display
    component_7seg.blink_rate = 0
    component_7seg.fill(0)
    # turn off the pushbutton's LED
    for pin in button._rgb:
        pin.value = True

######
# MAIN
######
# QUESTION BANK
# Each category has:
#   "choices" -> every answer choice listed in the manual for that category
#   2 questions each, as ("question", "correct answer")
HISTORY = {
    "choices": [
        "Lyndon B. Johnson",
        "Thomas Jefferson",
        "George Washington",
        "James Madison",
        "James Monroe",
        "Thomas Edison",
        "Nikola Tesla",
        "Benjamin Franklin",
        "Albert Einstein",
        "1901",
        "1861",
        "1812",
        "1776",
    ],
    "easy": [
        ("Who was the first president of the United States?", "George Washington"),
        ("Who was the third president of the United States?", "Thomas Jefferson"),
    ],
    "medium": [
        ("Who is famous for his kite experiment with electricity?", "Benjamin Franklin"),
        ("What year was the Declaration of Independence signed?", "1776"),
    ],
    "hard": [
        ("What year did the American Civil War start?", "1861"),
        ("Who was the fourth president of the United States?", "James Madison"),
    ],
}

MATH = {
    "choices": [
        "270",
        "360",
        "100",
        "180",
        "40",
        "27",
        "60",
        "90",
        "135",
        "120",
        "150",
        "115",
    ],
    "easy": [
        ("What is 9 x 3?", "27"),
        ("How many degrees are in a right angle?", "90"),
    ],
    "medium": [
        ("What's the sum of the angles in a triangle?", "180"),
        ("What is 25% of 240?", "60"),
    ],
    "hard": [
        ("If a train travels 60 miles per hour for 2.5 hours, how many miles does it travel?", "150"),
        ("What is the area of a rectangle that is 10 feet by 12 feet?", "120"),
    ],
}

# add MATH, SCIENCE, MEMES, GEOGRAPHY here in the same format, then list them below
CATEGORIES = {
    "History": HISTORY,
    "Math": MATH,
    "Science": SCIENCE,
    "Meme": MEME,
    "Geography": GEOGRAPHY,
}


# initialize the LCD GUI
window = Tk()
gui = Lcd(window)

# initialize the bomb strikes and active phases (i.e., not yet defused)
strikes_left = NUM_STRIKES
active_phases = NUM_PHASES

# "boot" the bomb
gui.after(1000, bootup)

# display the LCD GUI
window.mainloop()
