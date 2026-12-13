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
        self._gui.setTimer(self._timer)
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
            self._sound.playMusic(MUSIC,MUSIC_VOLUME)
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
        game = self._game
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
        self._gui.after(100, self._gui.conclusion, won, self._game.points, self._game.lose_reason)
    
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
        return f"Switches {self._toggles}    Keypad {str(self._keypad) or '-'}    Wires{self._wires}"
        
    # status line
    def _status(self):
        return f"Points: {self._game.points}     \u2022    Strikes in a row: {self._game.wrong_streak}/{MAX_WRONG_STREAK}"
    
    # sets the buttons LED color 
    def _led(self, color):
        if (self._button):
            self._button.setColor(color)                  
                             
###########
# functions
###########
# generates the bootup sequence on the LCD
def bootup(n=0):
    # if we're not animating (or we're at the end of the bootup text)
    if (not ANIMATE or n == len(boot_text)):
        # if we're not animating, render the entire text at once (and don't process \x00)
        if (not ANIMATE):
            gui.setBootText(boot_text.replace("\x00", ""))
        # give players time to ready then start
        gui.after(1500, begin)
    # if we're animating
    else:
        # add the next character (but don't render \x00 since it specifies a longer pause)
        if (boot_text[n] != "\x00"):
            gui.addBootText(boot_text[n])

        # scroll the next character after a slight delay (\x00 is a longer delay)
        gui.after(25 if boot_text[n] != "\x00" else 750, bootup, n + 1)

# sets up the game GUI and starts the bomb
def begin():
    gui.setup()
    bomb = Bomb(gui)
    bomb.start()
    print("Game started")


######
# MAIN
######
# make sure the question bank has no mistakes before starting
problems = check_bank()
if (problems):
    print("Fix these problems in the question bank (bomb_configs.py) first:")
    for problem in problems:
        print("  " + problem)
    exit(1)

# initialize the LCD GUI
print("Starting the bomb...")
window = Tk()
gui = Lcd(window)

# "boot" the bomb
gui.after(1000, bootup)

# display the LCD GUI
window.mainloop()
