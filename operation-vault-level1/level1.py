"""Level 1 - Explorers  (Python Junior L1)

CONTENT ONLY.  The engine (ctf.py) calls build(seed) once per crew, so every crew gets
DIFFERENT data and DIFFERENT answers (no copying between crews).
Edit the texts, word lists and hints freely. Keep these rules:
  * every lock has exactly 3 pieces (A, B, C)
  * piece["answer"] and lock["code"] must be strings
  * starter files must be plain ASCII
"""
import random

LEVEL = {"name": "Level 1: Explorers", "audience": "Python Junior L1"}

WORDS = ["castle", "rocket", "dragon", "pirate", "jungle", "planet", "rabbit", "tunnel", "bridge",
         "garden", "pencil", "window", "button", "monkey", "turtle", "silver", "golden", "forest",
         "candle", "shadow", "puzzle", "magnet", "ladder", "anchor", "harbor", "laptop", "banana",
         "island", "thunder", "compass", "lantern", "falcon", "pyramid", "volcano", "octopus", "giraffe"]

SENTENCES_VOWELS = [
    "the quick brown fox jumps over the lazy dog",
    "programming is a superpower for creative people",
    "every crew needs a plan and good teamwork",
    "the secret code is hidden inside the vault",
    "robots can learn to play chess and football",
    "our club builds games and apps every weekend",
    "bright stars shine over the sleeping city",
    "a clever agent always checks the map twice",
]

SENTENCES_PARAGRAPH = [
    "The agents walk quietly down the long corridor.",
    "A red light blinks above the heavy steel door.",
    "Nobody saw the cat sleeping near the camera.",
    "Someone left a map under the old wooden desk.",
    "The guard drinks tea and reads the news.",
    "Soft music plays from a tiny radio.",
    "Three keys hang on a silver hook.",
    "Shadows move slowly along the cold wall.",
]

VOWEL_WORDS = ["island", "anchor", "engine", "orange", "umbrella", "eagle", "apple", "otter", "igloo",
               "elephant", "octopus", "unicorn", "artist", "iceberg", "owl", "ant"]
CONSONANT_WORDS = ["castle", "rocket", "dragon", "pirate", "jungle", "planet", "rabbit", "tunnel",
                   "bridge", "garden", "pencil", "window", "button", "monkey", "turtle", "silver",
                   "forest", "candle", "shadow", "puzzle", "magnet", "ladder", "harbor", "laptop",
                   "banana", "thunder", "compass", "lantern", "falcon", "pyramid", "volcano", "giraffe"]

ALPHABET = "abcdefghijklmnopqrstuvwxyz"


def shift(word, k):
    return "".join(ALPHABET[(ALPHABET.index(ch) + k) % 26] for ch in word)


def header(lock_no, lock_name, label, role, mission):
    lines = ["# " + "=" * 62,
             "#  OPERATION VAULT  -  Lock %d: %s" % (lock_no, lock_name),
             "#  Piece %s: %s" % (label, role),
             "# " + "=" * 62,
             "#  MISSION: " + mission,
             "#  1) Finish the TODO lines.   2) Run the program (F5 in IDLE, green",
             "#  button in Thonny).   3) Type the fragment it prints into the website.",
             "# " + "=" * 62, ""]
    return "\n".join(lines)


def piece(role, html, fname, code, answer, hints):
    return {"role": role, "html": html, "file": (fname, code), "answer": str(answer), "hints": hints}


# ---------------------------------------------------------------- Lock 1
def lock1(r):
    wa, wc = r.sample(WORDS, 2)
    sentence = r.choice(SENTENCES_VOWELS)
    vowels = sum(1 for ch in sentence if ch in "aeiou")
    A = piece("The Decoder",
        "<p>An enemy spy hid a secret word by moving every letter <b>one step forward</b> in the alphabet "
        "(a becomes b, b becomes c...). Move each letter <b>one step back</b> to read the real word.</p>"
        "<p>Your fragment is that word.</p>",
        "lock1_A_decoder.py",
        header(1, "The Front Door", "A", "The Decoder", "Reveal the secret word.") +
        'secret = "%s"\nalphabet = "abcdefghijklmnopqrstuvwxyz"\n\nresult = ""\nfor letter in secret:\n'
        '    position = alphabet.index(letter)   # place of the letter in the alphabet (a = 0, b = 1, ...)\n'
        '    # TODO 1: make new_position one step BACK (position minus 1)\n'
        '    new_position = position\n'
        '    # TODO 2: add the letter found at new_position to result\n'
        '    result = result + letter\n\nprint("Your fragment is:", result)\n' % shift(wa, 1),
        wa,
        ["In Python, counting starts at 0: 'a' is position 0, 'b' is position 1.",
         "Going one step back means position - 1. The letter at a place is alphabet[place].",
         "TODO 1:  new_position = position - 1\nTODO 2:  result = result + alphabet[new_position]"])
    B = piece("The Counter",
        "<p>How many <b>vowels</b> (a, e, i, o, u) are hidden in the sentence? Let a loop do the counting.</p>"
        "<p>Your fragment is the number of vowels.</p>",
        "lock1_B_counter.py",
        header(1, "The Front Door", "B", "The Counter", "Count the vowels.") +
        'sentence = "%s"\nvowels = "aeiou"\n\ncount = 0\nfor letter in sentence:\n'
        '    # TODO: if the letter is in vowels, add 1 to count\n    pass\n\n'
        'print("Your fragment is:", count)\n' % sentence,
        vowels,
        ["Inside the loop you need an if: if letter in vowels:",
         "When the if is true, add one: count = count + 1",
         "Replace 'pass' with these two lines (keep the spaces at the start!):\n    if letter in vowels:\n        count = count + 1"])
    C = piece("The Reverser",
        "<p>An agent wrote a word <b>backwards</b> to hide it. Turn it around again.</p>"
        "<p>Your fragment is the real word.</p>",
        "lock1_C_reverser.py",
        header(1, "The Front Door", "C", "The Reverser", "Write the word the right way round.") +
        'mixed_up = "%s"\n\n# TODO: make word hold mixed_up written backwards\nword = mixed_up\n\n'
        'print("Your fragment is:", word)\n' % wc[::-1],
        wc,
        ["Python can slice text with three numbers: text[start:end:step]. A step of -1 walks backwards.",
         "Leave start and end empty and use the step: mixed_up[::-1]",
         "word = mixed_up[::-1]"])
    return {"title": "The Front Door", "kind": "Split key",
            "story": "Every heist starts at the front door. Its code is split in three: each agent holds one fragment. "
                     "Solve your piece, tell your crew your fragment, then join the fragments in order A, B, C.",
            "code": "%s-%d-%s" % (wa, vowels, wc), "code_help": "Fragment A, then B, then C, joined with dashes. Example: one-2-three",
            "pieces": [A, B, C]}


# ---------------------------------------------------------------- Lock 2
def lock2(r):
    while True:
        text = " ".join(r.sample(SENTENCES_PARAGRAPH, r.choice([3, 4])))
        n = len(text.split())
        if 20 <= n <= 40:
            break
    evens = sum(k for k in range(1, n + 1) if k % 2 == 0)
    digits = sum(int(d) for d in str(evens))
    A = piece("The Word Counter",
        "<p>How many <b>words</b> are in the text? Python can split text into a list of words, and count a list.</p>"
        "<p>Your fragment is that number. <b>Tell it to the agent holding piece B!</b></p>",
        "lock2_A_wordcounter.py",
        header(2, "The Corridor", "A", "The Word Counter", "Count the words in the text.") +
        'text = "%s"\n\n# TODO 1: split the text into a list of words with text.split()\nwords = []\n'
        '# TODO 2: count the words with len(words)\nhow_many = 0\n\nprint("Your fragment is:", how_many)\n' % text,
        n,
        ["text.split() cuts the text at every space and gives you a list.",
         "words = text.split()  and  how_many = len(words)",
         "TODO 1:  words = text.split()\nTODO 2:  how_many = len(words)"])
    B = piece("The Even Adder",
        "<p>Ask the agent holding <b>piece A</b> for their number. Call it N.</p>"
        "<p>Add up all the <b>even</b> numbers from 1 to N (2 + 4 + 6 + ...). Your fragment is the total. "
        "<b>Tell it to the agent holding piece C!</b></p>",
        "lock2_B_evenadder.py",
        header(2, "The Corridor", "B", "The Even Adder", "Add the even numbers from 1 to N.") +
        'n = 0   # <-- change this 0 into the number agent A gave you\n\ntotal = 0\nfor number in range(1, n + 1):\n'
        '    # TODO: if number is even (number % 2 == 0) add it to total\n    pass\n\nprint("Your fragment is:", total)\n',
        evens,
        ["A number is even when dividing it by 2 leaves nothing over: number % 2 == 0",
         "if number % 2 == 0:  then  total = total + number",
         "Replace 'pass' with:\n    if number % 2 == 0:\n        total = total + number"])
    C = piece("The Digit Detective",
        "<p>Ask the agent holding <b>piece B</b> for their number. Call it M.</p>"
        "<p>Add up the <b>digits</b> of M (for 345 that is 3 + 4 + 5). Your fragment is that total.</p>",
        "lock2_C_digitdetective.py",
        header(2, "The Corridor", "C", "The Digit Detective", "Add the digits of M.") +
        'm = 0   # <-- change this 0 into the number agent B gave you\n\ntotal = 0\nfor digit in str(m):\n'
        '    # TODO: add this digit to total (int(digit) turns text into a number)\n    pass\n\nprint("Your fragment is:", total)\n',
        digits,
        ["str(m) turns the number into text, so the loop can visit one digit at a time.",
         "Each digit is still text. int(digit) turns it back into a number you can add.",
         "Replace 'pass' with:\n    total = total + int(digit)"])
    return {"title": "The Corridor", "kind": "Relay",
            "story": "A long corridor guarded by a chain of puzzles. Each agent needs the answer of the one before! "
                     "Talk to each other: A tells B, B tells C.",
            "code": "%d-%d-%d" % (n, evens, digits), "code_help": "Fragment A, then B, then C, joined with dashes. Example: 12-34-5",
            "pieces": [A, B, C]}


# ---------------------------------------------------------------- Lock 3
def lock3(r):
    k = r.randint(3, 9)
    big = r.sample(range(31, 61), k)
    small = r.sample(range(1, 31), 30 - k)
    nums_b = big + small
    r.shuffle(nums_b)
    word = r.choice([w for w in WORDS if len(w) >= 5])
    m = r.randint(8, 15)
    mult3 = r.sample(range(3, 49, 3), m)
    others = r.sample([x for x in range(1, 51) if x % 3], 40 - m)
    nums_c = mult3 + others
    r.shuffle(nums_c)
    A = piece("The Message Reader",
        "<p>A message was scrambled by moving every letter <b>forward</b> by a secret number of steps. "
        "The agent holding <b>piece B</b> can find that secret number: ask them for it.</p>"
        "<p>Move every letter <b>back</b> that many steps. Your fragment is the real word.</p>",
        "lock3_A_messagereader.py",
        header(3, "The Library", "A", "The Message Reader", "Unscramble the message.") +
        'scrambled = "%s"\nshift = 0   # <-- change this 0 into the secret number agent B found\n\n'
        'alphabet = "abcdefghijklmnopqrstuvwxyz"\nresult = ""\nfor letter in scrambled:\n'
        '    position = alphabet.index(letter)\n'
        '    # TODO 1: new_position = position minus shift\n    new_position = position\n'
        '    # TODO 2: add alphabet[new_position] to result\n    result = result + letter\n\n'
        'print("Your fragment is:", result)\n' % shift(word, k),
        word,
        ["First get the secret number from agent B, and put it in 'shift'.",
         "Going back by the shift means position - shift. (Python even handles going below 0 for you!)",
         "TODO 1:  new_position = position - shift\nTODO 2:  result = result + alphabet[new_position]"])
    B = piece("The Key Keeper",
        "<p>The secret number is hidden in the list: it is <b>how many numbers are bigger than 30</b>.</p>"
        "<p>Your fragment is that number. <b>Tell it to the agent holding piece A</b> - they cannot read their message without it!</p>",
        "lock3_B_keykeeper.py",
        header(3, "The Library", "B", "The Key Keeper", "Count the numbers bigger than 30.") +
        'numbers = %s\n\ncount = 0\nfor number in numbers:\n    # TODO: if number is bigger than 30, add 1 to count\n    pass\n\n'
        'print("Your fragment is:", count)\n' % nums_b,
        k,
        ["Bigger than 30 is written like this in Python: number > 30",
         "if number > 30:  then  count = count + 1",
         "Replace 'pass' with:\n    if number > 30:\n        count = count + 1"])
    C = piece("The Treasure Counter",
        "<p>The library hides treasures numbered on a list. Count how many numbers are in the <b>3 times table</b> "
        "(divisible by 3).</p><p>Your fragment is that count.</p>",
        "lock3_C_treasurecounter.py",
        header(3, "The Library", "C", "The Treasure Counter", "Count the numbers divisible by 3.") +
        'numbers = %s\n\ncount = 0\nfor number in numbers:\n    # TODO: if number is divisible by 3 (number %% 3 == 0), add 1 to count\n    pass\n\n'
        'print("Your fragment is:", count)\n' % nums_c,
        m,
        ["The % sign gives the remainder of a division. A number in the 3 times table leaves remainder 0 when divided by 3.",
         "if number % 3 == 0:  then  count = count + 1",
         "Replace 'pass' with:\n    if number % 3 == 0:\n        count = count + 1"])
    return {"title": "The Library", "kind": "Shared secret",
            "story": "The real map is hidden in the library. One agent holds a scrambled message, another holds the key to read it, "
                     "and the third counts the treasures. Nobody can finish alone!",
            "code": "%s-%d-%d" % (word, k, m), "code_help": "Fragment A, then B, then C, joined with dashes. Example: apple-3-12",
            "pieces": [A, B, C]}


# ---------------------------------------------------------------- Lock 4
def lock4(r):
    nums_a = [r.randint(1, 20) for _ in range(30)]
    a = sum(x for x in nums_a if x > 10)
    b = r.randint(5, 9)
    words_b = r.sample(VOWEL_WORDS, b) + r.sample(CONSONANT_WORDS, 25 - b)
    r.shuffle(words_b)
    c = r.randint(3, 8)
    nums_c = [7] * c + [r.choice([x for x in range(1, 13) if x != 7]) for _ in range(60 - c)]
    r.shuffle(nums_c)
    A = piece("The Adder",
        "<p>Add up <b>only the numbers bigger than 10</b> in the list. Your fragment is the total.</p>",
        "lock4_A_adder.py",
        header(4, "The Vault Door", "A", "The Adder", "Add the numbers bigger than 10.") +
        'numbers = %s\n\ntotal = 0\nfor number in numbers:\n    # TODO: if number is bigger than 10, add it to total\n    pass\n\n'
        'print("Your fragment is:", total)\n' % nums_a,
        a,
        ["Same idea as counting, but this time you add the number itself, not just 1.",
         "if number > 10:  then  total = total + number",
         "Replace 'pass' with:\n    if number > 10:\n        total = total + number"])
    B = piece("The Word Hunter",
        "<p>How many words in the list <b>start with a vowel</b> (a, e, i, o, u)? Your fragment is that number.</p>",
        "lock4_B_wordhunter.py",
        header(4, "The Vault Door", "B", "The Word Hunter", "Count the words starting with a vowel.") +
        'words = %s\n\ncount = 0\nfor word in words:\n    # TODO: if the FIRST letter of the word (word[0]) is a vowel, add 1 to count\n    pass\n\n'
        'print("Your fragment is:", count)\n' % words_b,
        b,
        ["word[0] is the first letter of a word. You can ask: if word[0] in \"aeiou\":",
         "if word[0] in \"aeiou\":  then  count = count + 1",
         "Replace 'pass' with:\n    if word[0] in \"aeiou\":\n        count = count + 1"])
    C = piece("The Seven Spotter",
        "<p>How many times does the number <b>7</b> appear in the list? Your fragment is that count.</p>",
        "lock4_C_sevenspotter.py",
        header(4, "The Vault Door", "C", "The Seven Spotter", "Count the sevens.") +
        'numbers = %s\n\ncount = 0\nfor number in numbers:\n    # TODO: if number is 7, add 1 to count (careful: two equal signs ==)\n    pass\n\n'
        'print("Your fragment is:", count)\n' % nums_c,
        c,
        ["To compare two things Python uses TWO equal signs: number == 7",
         "if number == 7:  then  count = count + 1",
         "Replace 'pass' with:\n    if number == 7:\n        count = count + 1"])
    return {"title": "The Vault Door", "kind": "Final calculation",
            "story": "The last door! Each agent finds a number. The final code is NOT the three fragments joined: "
                     "your crew must calculate (A + B) x C together. Python can do the maths for you!",
            "code": str((a + b) * c), "code_help": "Calculate (A + B) x C and type the single number (no dashes).",
            "pieces": [A, B, C]}


def build(seed):
    r = random.Random(seed)
    return [lock1(r), lock2(r), lock3(r), lock4(r)]
