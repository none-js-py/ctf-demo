#!/usr/bin/env python3
"""Run this after editing level1.py.  It builds the puzzles for many different crews and checks that
(1) every starter file is valid Python, (2) following the hints really produces the stored answer.
    python verify_puzzles.py
"""
import contextlib, importlib, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
cfg = json.load(open(os.path.join(HERE, "config.json"))) if os.path.exists(os.path.join(HERE, "config.json")) else {"level": 1}
LV = importlib.import_module("level%d" % cfg.get("level", 1))


def run(src):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(src, "starter", "exec"), {})
    m = re.search(r"Your fragment is: (.*)", out.getvalue())
    return m.group(1).strip() if m else None


def pass_block(piece):
    h = piece["hints"][-1]
    m = re.search(r"Replace 'pass' with[^\n]*:\n(.*)$", h, re.S)
    return m.group(1) if m else None


def solve(piece, src, prev):
    """Apply the 'near answer' hint to the starter file the way a student would, then run it."""
    blk = pass_block(piece)
    if blk is not None:
        src = src.replace("    pass\n", blk + "\n")
    return src


def main(n=300):
    for seed in range(n):
        locks = LV.build(seed)
        for li, lock in enumerate(locks):
            assert len(lock["pieces"]) == 3, "every lock needs 3 pieces"
            prev = None
            for j, p in enumerate(lock["pieces"]):
                name, src = p["file"]
                assert src.isascii(), "%s must be plain ASCII" % name
                compile(src, name, "exec")                         # starter is valid Python
                run(src)                                           # ...and runs without crashing
                s = solve(p, src, prev)
                # relay / shared-secret placeholders: feed the previous answers in, like the crew does
                if (li, j) == (1, 1): s = s.replace("n = 0 ", "n = %s " % lock["pieces"][0]["answer"], 1)
                if (li, j) == (1, 2): s = s.replace("m = 0 ", "m = %s " % lock["pieces"][1]["answer"], 1)
                if (li, j) == (2, 0): s = s.replace("shift = 0 ", "shift = %s " % lock["pieces"][1]["answer"], 1)
                if (li, j) == (0, 0):
                    s = s.replace("new_position = position\n", "new_position = position - 1\n").replace("result = result + letter", "result = result + alphabet[new_position]")
                if (li, j) == (0, 2): s = s.replace("word = mixed_up", "word = mixed_up[::-1]")
                if (li, j) == (1, 0): s = s.replace("words = []", "words = text.split()").replace("how_many = 0", "how_many = len(words)")
                if (li, j) == (2, 0):
                    s = s.replace("new_position = position\n", "new_position = position - shift\n").replace("result = result + letter", "result = result + alphabet[new_position]")
                got = run(s)
                assert got == p["answer"], "seed %d lock %d piece %s: starter+hint gives %r but answer is %r" % (seed, li + 1, "ABC"[j], got, p["answer"])
            a = [p["answer"] for p in lock["pieces"]]
            if li == 3:
                assert lock["code"] == str((int(a[0]) + int(a[1])) * int(a[2]))
            else:
                assert lock["code"] == "-".join(a), (li, lock["code"], a)
    print("OK - %d different crews x 4 locks x 3 pieces: all starters run, all hints lead to the stored answers, all codes match." % n)


if __name__ == "__main__":
    main()
