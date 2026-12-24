/* The coach's sentences. {x} is filled in by coach.js. */
const DOES = {
 "mate": [
  "delivers checkmate",
  "ends the game with checkmate",
  "is checkmate"
 ],
 "promote": [
  "promotes a pawn to a {new}",
  "turns a pawn into a {new}",
  "gets a new {new} on the board"
 ],
 "castle": [
  "castles to keep the king safe",
  "brings the king to safety by castling",
  "castles and connects the king with a rook"
 ],
 "win": [
  "wins the {victim} on {to}",
  "picks up the {victim} on {to}",
  "grabs the {victim} on {to}"
 ],
 "recapture": [
  "recaptures on {to}",
  "takes back on {to}",
  "wins the material back on {to}"
 ],
 "trade": [
  "trades a {own} for a {victim}",
  "exchanges the {own} for a {victim}",
  "offers a trade by taking the {victim} on {to}"
 ],
 "swap": [
  "trades {victim}s",
  "exchanges {victim}s",
  "swaps {victim}s on {to}"
 ],
 "sacrifice": [
  "gives up the {own} for the {victim} on {to}",
  "sacrifices the {own} on {to}",
  "invests the {own} to open the position"
 ],
 "fork": [
  "forks {a} and {b}",
  "attacks {a} and {b} at once",
  "hits two targets, {a} and {b}"
 ],
 "pin": [
  "pins {a} to {b}",
  "freezes {a} in front of {b}",
  "ties {a} down in front of {b}"
 ],
 "check": [
  "gives check",
  "puts the king in check",
  "checks the king"
 ],
 "attack": [
  "attacks {a} on {at}",
  "threatens to take {a} on {at}",
  "puts pressure on {a} on {at}"
 ],
 "save": [
  "moves the {own} out of danger",
  "brings the {own} to a safer square",
  "gets the {own} away from an attack"
 ],
 "defend": [
  "protects {a} on {at}",
  "adds a defender to {a} on {at}",
  "guards {a} on {at}"
 ],
 "center": [
  "claims space in the center",
  "puts a pawn in the center",
  "fights for the central squares"
 ],
 "develop": [
  "develops the {own}",
  "brings the {own} into the game",
  "gets the {own} off the back rank"
 ],
 "file": [
  "puts the rook on an open file",
  "gives the rook an open file",
  "takes control of an open file"
 ],
 "passed": [
  "pushes a passed pawn",
  "moves a passed pawn closer to promotion",
  "advances a passed pawn"
 ],
 "king": [
  "brings the king closer to the center",
  "activates the king for the endgame",
  "uses the king as a fighting piece"
 ]
};
const LINES = {
 "good": [
  "Good move, it {does}.",
  "Nice, that {does}.",
  "Well played, this {does}.",
  "I like it, this {does}."
 ],
 "good_plain": [
  "Good, solid move.",
  "That works well.",
  "A sensible move.",
  "A reasonable choice."
 ],
 "best": [
  "Excellent, the best move here. It {does}.",
  "Exactly right. It {does}.",
  "Great find. It {does}."
 ],
 "best_plain": [
  "Excellent, that was the best move.",
  "Exactly right, the strongest choice.",
  "Great find, nothing was better."
 ],
 "inaccuracy": [
  "Playable, but {best} was a little better.",
  "Not bad, though {best} was more accurate.",
  "That is okay, but {best} was stronger."
 ],
 "mistake": [
  "That is a mistake, because {why}.",
  "Careful, that is a mistake: {why}.",
  "Not the best idea, because {why}."
 ],
 "blunder": [
  "That is a blunder, because {why}.",
  "Ouch, a big mistake: {why}.",
  "That is a serious error, because {why}."
 ],
 "missed_mate": [
  "You missed checkmate: {best} ends the game.",
  "Look again, {best} was checkmate.",
  "So close, {best} was checkmate."
 ],
 "better": [
  "Better was {best}, which {does}.",
  "Instead, {best} {does}.",
  "Try {best} next time, it {does}."
 ],
 "short_bad": [
  "{grade}: {best} was better, it {does}.",
  "{grade}. Instead, {best} {does}.",
  "{grade}: {best} {does}."
 ],
 "foe": [
  "{foe} {does}.",
  "With {move}, {foe} {does}.",
  "{foe} plays {move} and {does}.",
  "{move}: this {does}."
 ],
 "foe_capture": [
  "{foe} {does}.",
  "Now {foe} {does}.",
  "Here {foe} {does}."
 ],
 "foe_quiet": [
  "{foe} continues with {move}.",
  "{foe} plays {move}.",
  "{foe} answers with {move}.",
  "Here comes {move} from {foe}."
 ],
 "mate_threat": [
  "Careful, {foe} threatens checkmate with {move}.",
  "Warning: {move} would be checkmate.",
  "Watch out, {foe} wants {move}, and that is mate."
 ],
 "forced_mate": [
  "Danger, {foe} has a forced checkmate. Defend your king.",
  "Be very careful, your king is close to being mated.",
  "Your king is in serious danger here."
 ],
 "in_check": [
  "Move the king, block the check, or capture the attacker.",
  "You must answer the check before anything else.",
  "First, deal with the check."
 ],
 "under_attack": [
  "Defend it or move it away.",
  "Make sure it is protected.",
  "Do not leave it there without help."
 ],
 "loose": [
  "Your {own} on {at} is in danger.",
  "Watch your {own} on {at}, it can be taken.",
  "Look after your {own} on {at}."
 ],
 "fork_threat": [
  "Watch out for {move}, it would fork {a} and {b}.",
  "{foe} may fork {a} and {b} with {move}.",
  "Beware of {move}, forking {a} and {b}."
 ],
 "fork_help": [
  "Save the more valuable piece first.",
  "Look for a move that rescues both.",
  "See if you can capture the attacker."
 ],
 "pin_help": [
  "A pinned piece is a poor defender.",
  "Try to break the pin soon.",
  "Do not count on that piece for now."
 ],
 "foe_error": [
  "That was a mistake. Look for a strong reply.",
  "{foe} slipped here. Can you punish it?",
  "This gives you a chance. Look carefully."
 ],
 "tip_castle": [
  "You can castle now to protect your king.",
  "Think about castling soon.",
  "Castling would make your king safer."
 ],
 "tip_develop": [
  "Bring out your knights and bishops.",
  "Try to develop a new piece each move.",
  "Your pieces on the back rank want to join."
 ],
 "tip_center": [
  "Try to place a pawn in the center.",
  "Fight for the central squares.",
  "Control of the center gives your pieces room."
 ],
 "tip_king": [
  "In the endgame, your king should become active.",
  "Walk your king toward the center now.",
  "Use your king, it is strong in endgames."
 ],
 "tip_passed": [
  "Your pawn on {at} is passed. Try to promote it.",
  "Push your passed pawn on {at} when it is safe.",
  "Support your passed pawn on {at} with your pieces."
 ],
 "tip_plan": [
  "Before you move, check every capture and check.",
  "Ask yourself what your opponent wants.",
  "Improve your least active piece."
 ],
 "eval_up": [
  "You are clearly better here.",
  "You have the upper hand.",
  "Your position is winning, stay careful."
 ],
 "eval_down": [
  "You are under pressure, so defend patiently.",
  "Your position is difficult, stay alert.",
  "Look for ways to make things complicated."
 ],
 "eval_even": [
  "The position is about equal.",
  "Both sides have chances here.",
  "Nobody has a clear advantage."
 ],
 "end_win": [
  "Well done, you won the game!",
  "Congratulations, you win!",
  "Great game, the win is yours!"
 ],
 "end_loss": [
  "You lost this one, but there is something to learn.",
  "Not this time. Let us look back.",
  "A tough loss. Here is the review."
 ],
 "end_draw": [
  "The game is a draw.",
  "It ends in a draw.",
  "Neither side wins, it is a draw."
 ],
 "end_pvp": [
  "{foe} wins the game.",
  "The game goes to {foe}.",
  "Victory for {foe}."
 ],
 "sum_best": [
  "{who} best move was {move}, on move {n}.",
  "The highlight was {move}, on move {n}.",
  "The strongest moment was {move}, on move {n}."
 ],
 "sum_worst": [
  "{who} biggest mistake was {move}, on move {n}.",
  "The most costly move was {move}, on move {n}.",
  "Things went wrong with {move}, on move {n}."
 ],
 "sum_clean": [
  "There were no serious mistakes. Very solid play.",
  "You avoided every big mistake.",
  "No blunders at all, keep that up."
 ]
};
const LESSONS = {
 "material": [
  "Lesson: before each move, check that all your pieces are safe.",
  "Lesson: look at what your opponent can capture next.",
  "Lesson: count attackers and defenders before you move."
 ],
 "mate": [
  "Lesson: always look at threats against your king first.",
  "Lesson: give your king an escape square in time.",
  "Lesson: check every possible check before you move."
 ],
 "fork": [
  "Lesson: watch for one piece attacking two of yours.",
  "Lesson: knights love forks, so watch their jumps.",
  "Lesson: avoid placing two valuable pieces on forking squares."
 ],
 "missed": [
  "Lesson: look for captures and checks before quiet moves.",
  "Lesson: when you see a good move, look for a better one.",
  "Lesson: check whether your opponent has left something undefended."
 ],
 "general": [
  "Lesson: take a moment to compare two candidate moves.",
  "Lesson: ask what each move changes on the board.",
  "Lesson: improve your worst piece when nothing is urgent."
 ]
};
