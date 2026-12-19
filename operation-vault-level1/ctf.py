#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OPERATION VAULT - CTF server (Python 3.8+, no extra packages).

    python ctf.py          run the real event
    python ctf.py --demo   self-playing rehearsal with bot crews (separate save file)

Pages:  /  players   /board  projector   /admin  control room   /ref  referee view
Edit config.json for passwords, timings and colours. Content lives in level1.py.
"""
import copy, csv, hashlib, importlib, io, json, mimetypes, os, random, re, secrets, socket, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html import escape
from urllib.parse import urlparse, parse_qs, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
RES_DIR = os.path.join(HERE, "results")
DEMO = "--demo" in sys.argv
STATE_PATH = os.path.join(HERE, "demo_state.json" if DEMO else "vault_state.json")
CFG_PATH = os.path.join(HERE, "config.json")
DEFAULT_CFG = {
    "event_name": "Operation Vault", "club_name": "Algorithmics Agadir", "level": 1, "port": 8000,
    "admin_password": "admin2026", "referee_password": "referee2026",
    "duration_minutes": 100, "police_seconds": 180,
    "stuck_yellow_minutes": 10, "stuck_red_minutes": 15,
    "hint_costs": [1, 2, 4], "accent": "#3ddc84", "gold": "#f5c542",
}


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    if os.path.exists(CFG_PATH):
        try:
            cfg.update(json.load(open(CFG_PATH, encoding="utf-8")))
        except Exception as e:
            print("WARNING: config.json is broken (%s) - using defaults" % e)
    else:
        json.dump(DEFAULT_CFG, open(CFG_PATH, "w", encoding="utf-8"), indent=2)
    cfg["port"] = int(os.environ.get("CTF_PORT", cfg["port"]))
    cfg["admin_password"] = os.environ.get("CTF_ADMIN", cfg["admin_password"])
    cfg["referee_password"] = os.environ.get("CTF_REF", cfg["referee_password"])
    return cfg


CFG = load_cfg()
sys.path.insert(0, HERE)
LV = importlib.import_module("level%d" % CFG["level"])
NL, NP = len(LV.build(1)), 3
PL = 100.0 / NL                                   # damage per lock
D_PIECE, D_LOCK, D_FIRST = PL * 0.2, PL * 0.4, PL * 0.12
LOCK = threading.RLock()
LABELS = "ABC"
WRONG = ["Not quite - read the mission again and try once more!", "Almost! Check your code line by line.",
         "That is not it. Time to debug!", "Hmm, no luck. Did you run the whole program?", "Task failed successfully. Try again!"]
MEMES = ["Task failed successfully", "Skill issue detected", "This is fine", "Hackerman has entered the chat",
         "Stonks", "Error 418: I'm a teapot", "It works on my machine", "Sir, this is a vault",
         "Loading... please wait... still loading", "Have you tried turning it off and on again?"]
SENSITIVE = {"piece", "lock", "first", "hint"}     # hidden from the projector during a blackout


# ------------------------------------------------------------------ state
def fresh():
    return {"phase": "lobby", "elapsed": 0.0, "run_at": None, "dur": CFG["duration_minutes"] * 60,
            "police_s": CFG["police_seconds"], "police_until": 0, "police_left": 0, "mult": 1, "mult_until": 0,
            "blind_until": 0, "scene": {"name": "vaults", "crew": None, "text": ""}, "crews": {}, "next_id": 1,
            "tokens": {}, "events": [], "seq": 0, "audit": [], "undo": [], "locks_enabled": [True] * NL,
            "winner": None, "salt": secrets.token_hex(4), "msg_seq": 0, "broadcasts": [], "first": {}, "saved": 0}


S = fresh()
CONTENT, TRIES, MEMBER_WRONG = {}, {}, {}


def save():
    S["saved"] = time.time()
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(S, f)
    os.replace(tmp, STATE_PATH)


def load():
    global S
    if DEMO or not os.path.exists(STATE_PATH):
        return
    try:
        data = json.load(open(STATE_PATH, encoding="utf-8"))
    except Exception as e:
        print("WARNING: could not read the save file (%s). Starting fresh." % e)
        return
    base = fresh(); base.update(data); S = base
    if S["run_at"]:                      # server was restarted mid-game: pause and do not count the downtime
        S["elapsed"] += max(0, S["saved"] - S["run_at"]); S["run_at"] = None
        S["police_left"] = max(0, S["police_until"] - S["saved"]) if S["phase"] == "police" else 0
        if S["phase"] in ("running", "police"):
            S["phase"] = "paused"
            emit("pause", "Server restarted - game paused", sfx="none")


def now(): return time.time()


def gt():
    t = S["elapsed"]
    if S["run_at"]:
        t += now() - S["run_at"]
    return t


def remaining(): return max(0.0, S["dur"] - gt())


def emit(typ, text, crew=None, sfx=None, **extra):
    S["seq"] += 1
    S["events"].append({"id": S["seq"], "t": now(), "type": typ, "crew": crew, "text": text, "sfx": sfx or typ, "x": extra})
    del S["events"][:-300]


def audit(who, text):
    S["audit"].append({"t": now(), "who": who, "text": text}); del S["audit"][:-200]


def norm(s): return re.sub(r"\s+", "", str(s)).lower().replace("\u2013", "-").replace("\u2014", "-")


def ip_address():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


# ------------------------------------------------------------------ crews
def new_crew(name, members=()):
    cid = "c%d" % S["next_id"]; S["next_id"] += 1
    pins = {c["pin"] for c in S["crews"].values()}
    pin = "%04d" % secrets.randbelow(10000)
    while pin in pins:
        pin = "%04d" % secrets.randbelow(10000)
    S["crews"][cid] = {"id": cid, "name": name, "pin": pin, "members": [], "dmg": 0.0,
                       "locks": [{"pieces": {}, "open": None, "hints": {}} for _ in range(NL)], "hints_used": 0,
                       "pause_until": 0, "last_progress": gt(), "help": None, "wrong": 0, "cracked_at": None, "inbox": []}
    for m in members:
        add_member(S["crews"][cid], m)
    return S["crews"][cid]


def add_member(c, name):
    name = name.strip()[:24]
    if name and not any(m["name"].lower() == name.lower() for m in c["members"]):
        c["members"].append({"name": name, "active": True, "seen": 0})
    return name


def content(c):
    key = (c["id"], S["salt"])
    if key not in CONTENT:
        seed = int(hashlib.sha256(("%s|%s|%d" % (S["salt"], c["id"], CFG["level"])).encode()).hexdigest()[:12], 16)
        CONTENT[key] = LV.build(seed)
    return CONTENT[key]


def active(c): return [m for m in c["members"] if m["active"]]


def my_pieces(c, name, li):
    names = [m["name"] for m in active(c)]
    if name not in names:
        return []
    mi, n = names.index(name), len(names)
    return [(mi + li) % NP] if n >= NP else [j for j in range(NP) if (j + li) % n == mi]


def owners(c, li, j): return [m["name"] for m in active(c) if j in my_pieces(c, m["name"], li)]
def cur_lock(c): return next((i for i, l in enumerate(c["locks"]) if l["open"] is None), None)
def integrity(c): return int(round(max(0.0, 100.0 - c["dmg"])))
def find_crew(name): return next((c for c in S["crews"].values() if c["name"].lower() == name.lower()), None)


def ranking():
    def key(c):
        return (0, c["cracked_at"], 0, c["id"]) if c["cracked_at"] is not None else (1, -c["dmg"], c["last_progress"], c["id"])
    return sorted(S["crews"].values(), key=key)


# ------------------------------------------------------------------ game rules
def hurt(c, amount, scale=True):
    """Positive = damage, negative = repair. Damage is boosted during Double Damage and capped at 99% until the last lock opens."""
    if amount > 0 and scale and S["mult_until"] > now():
        amount *= S["mult"]
    c["dmg"] = max(0.0, c["dmg"] + amount)
    if c["cracked_at"] is None:
        c["dmg"] = min(99.0, c["dmg"])


def progress(c): c["last_progress"] = gt()


def solve_piece(c, li, j, by, silent=False):
    lk = c["locks"][li]
    if str(j) in lk["pieces"]:
        return
    lk["pieces"][str(j)] = {"by": by, "t": gt()}
    if not silent:
        hurt(c, D_PIECE); progress(c)
        emit("piece", "%s: %s cracked piece %s of Lock %d" % (c["name"], by, LABELS[j], li + 1), c["name"], "piece")


def open_lock(c, li, by, skip=False):
    lk = c["locks"][li]
    if lk["open"] is not None:
        return
    lk["open"] = gt()
    if skip:
        missing = [j for j in range(NP) if str(j) not in lk["pieces"]]
        for j in missing:
            solve_piece(c, li, j, "HQ", silent=True)
        hurt(c, D_PIECE * len(missing) + D_LOCK, scale=False)
    else:
        hurt(c, D_LOCK)
    progress(c)
    title = content(c)[li]["title"]
    first = str(li) not in S["first"] and not skip
    if first:
        S["first"][str(li)] = c["id"]; hurt(c, D_FIRST)
        emit("first", "FIRST BREACH on Lock %d (%s): %s!" % (li + 1, title, c["name"]), c["name"], "first")
    else:
        emit("lock", "%s opened Lock %d: %s" % (c["name"], li + 1, title), c["name"], "lock")
    if all(l["open"] is not None for l in c["locks"]):
        crack(c)


def crack(c):
    c["cracked_at"] = gt(); c["dmg"] = 100.0; c["help"] = None
    rank = sum(1 for x in S["crews"].values() if x["cracked_at"] is not None)
    if S["winner"] is None:
        S["winner"] = c["id"]
        S["scene"] = {"name": "vaults", "crew": None, "text": ""}
        emit("crack", "%s CRACKED THE VAULT AND WINS EVERYTHING!" % c["name"], c["name"], "crack", winner=True)
        if S["phase"] == "running":
            S["phase"] = "police"; S["police_until"] = now() + S["police_s"]
            emit("police", "Police are on the way! %d seconds left for the others." % S["police_s"], sfx="siren")
    else:
        emit("crack", "%s cracked the vault too (#%d)" % (c["name"], rank), c["name"], "lock", rank=rank)
    if all(x["cracked_at"] is not None for x in S["crews"].values()):
        finish("everyone cracked it")


def finish(why):
    if S["phase"] == "over":
        return
    S["elapsed"] = gt(); S["run_at"] = None; S["phase"] = "over"
    if S["winner"] is None and S["crews"]:
        top = ranking()[0]
        if top["dmg"] > 0:
            S["winner"] = top["id"]
    S["scene"] = {"name": "podium", "crew": None, "text": ""}
    emit("end", "The heist is over (%s)." % why, sfx="end")
    try:
        archive("auto")
    except Exception as e:
        print("could not save results:", e)
    save()


def tick():
    """Called before every request: advances time-based state."""
    if S["phase"] in ("running", "police"):
        if gt() >= S["dur"]:
            finish("time is up")
        elif S["phase"] == "police" and now() >= S["police_until"]:
            finish("the police arrived")


def throttle(c, name, per=10, limit=6, cool=20):
    """Blocks a player who gave 6 WRONG answers within 10 seconds (anti brute-force). Correct answers never count."""
    k = (c["id"], name); t = now()
    lst = [x for x in TRIES.get(k, []) if t - x < per]
    TRIES[k] = lst
    return "Too many wrong attempts! Wait a few seconds and think first." if len(lst) >= limit else None


def note_wrong(c, name):
    c["wrong"] += 1
    TRIES.setdefault((c["id"], name), []).append(now())


def guard(c):
    if S["phase"] not in ("running", "police"):
        return "The heist is not running right now."
    if now() < c["pause_until"]:
        return "HQ froze your crew for %d more seconds. Take a breath!" % (c["pause_until"] - now())
    return None


# ------------------------------------------------------------------ player API
def ok(msg="", **kw): return dict(ok=True, msg=msg, **kw)
def bad(msg, **kw): return dict(ok=False, msg=msg, **kw)


def who(token):
    r = S["tokens"].get(str(token))
    c = S["crews"].get(r[0]) if r else None
    m = next((m for m in c["members"] if m["name"] == r[1]), None) if c else None
    return (c, m) if m else (None, None)


def api_public():
    logo = next(("/" + n for n in ("logo.png", "logo.jpg", "logo.svg") if os.path.exists(os.path.join(HERE, n))), None)
    return dict(ok=True, event=CFG["event_name"], club=CFG["club_name"], accent=CFG["accent"], gold=CFG["gold"], logo=logo,
                level=getattr(LV, "LEVEL", {}).get("name", ""), phase=S["phase"],
                crews=[{"id": c["id"], "name": c["name"], "members": [m["name"] for m in c["members"]]}
                       for c in sorted(S["crews"].values(), key=lambda c: c["name"].lower())])


def api_join(d):
    c = S["crews"].get(d.get("crew"))
    if not c or str(d.get("pin", "")).strip() != c["pin"]:
        return bad("Wrong crew or PIN. Check your slip.")
    name = str(d.get("name", "")).strip()[:24]
    if not name:
        return bad("Please choose your name.")
    m = next((m for m in c["members"] if m["name"].lower() == name.lower()), None)
    if not m:
        add_member(c, name); m = c["members"][-1]
        audit("system", "%s joined %s (not on the roster)" % (name, c["name"]))
    m["seen"] = now()
    tok = secrets.token_urlsafe(9)
    S["tokens"][tok] = [c["id"], m["name"]]
    save()
    return ok("Welcome aboard, agent %s!" % m["name"], token=tok)


def piece_view(c, li, j, token):
    p, lk = content(c)[li]["pieces"][j], c["locks"][li]
    used = lk["hints"].get(str(j), 0); sol = lk["pieces"].get(str(j))
    costs = CFG["hint_costs"]
    return {"idx": j, "label": LABELS[j], "role": p["role"], "html": p["html"], "solved": bool(sol), "fragment": p["answer"] if sol else None,
            "hints": p["hints"][:used], "next_cost": costs[used] if used < len(p["hints"]) else None,
            "file": {"name": p["file"][0], "url": "/files/%s/%d/%d" % (token, li, j)}}


def api_me(token):
    c, m = who(token)
    if not c:
        return bad("Session expired - please join again.", expired=True)
    m["seen"] = now()
    cl = cur_lock(c); blind = now() < S["blind_until"]
    locks = []
    for li, lk in enumerate(c["locks"]):
        ct = content(c)[li]
        row = {"title": ct["title"], "kind": ct["kind"], "story": ct["story"], "code_help": ct["code_help"],
               "status": "done" if lk["open"] is not None else ("current" if li == cl else "locked"),
               "held": li == cl and not S["locks_enabled"][li]}
        if li == cl and not row["held"]:
            row["mine"] = [piece_view(c, li, j, token) for j in my_pieces(c, m["name"], li)]
            row["crew"] = [{"label": LABELS[j], "solved": str(j) in lk["pieces"], "owners": owners(c, li, j)} for j in range(NP)]
        locks.append(row)
    msgs = [x for x in c["inbox"][-12:]] + S["broadcasts"][-6:]
    msgs.sort(key=lambda x: x["id"])
    return dict(ok=True, phase=S["phase"], remaining=remaining(), name=m["name"], crew=c["name"],
                integrity=None if blind else integrity(c), blind=blind, cracked=c["cracked_at"] is not None,
                won=S["winner"] == c["id"], frozen=max(0, int(c["pause_until"] - now())), cur=cl, locks=locks,
                help=bool(c["help"]), msgs=msgs, teammates=[{"name": x["name"], "online": now() - x["seen"] < 10} for x in active(c)],
                police=max(0, int(S["police_until"] - now())) if S["phase"] == "police" else 0)


def api_piece(d):
    c, m = who(d.get("t"))
    if not c: return bad("Please join your crew first.")
    e = guard(c)
    if e: return bad(e)
    try: li, j = int(d.get("lock")), int(d.get("piece"))
    except (TypeError, ValueError): return bad("Bad request.")
    if li != cur_lock(c) or not S["locks_enabled"][li]: return bad("That lock is not open for you yet.")
    if j not in my_pieces(c, m["name"], li): return bad("That piece belongs to another agent.")
    if str(j) in c["locks"][li]["pieces"]: return ok("You already solved this piece.")
    e = throttle(c, m["name"])
    if e: return bad(e)
    p = content(c)[li]["pieces"][j]
    if norm(d.get("answer", "")) == norm(p["answer"]):
        solve_piece(c, li, j, m["name"]); save()
        return ok("Fragment accepted! Tell your crew: %s" % p["answer"], fragment=p["answer"])
    note_wrong(c, m["name"]); save()
    return bad(random.choice(WRONG))


def api_code(d):
    c, m = who(d.get("t"))
    if not c: return bad("Please join your crew first.")
    e = guard(c)
    if e: return bad(e)
    try: li = int(d.get("lock"))
    except (TypeError, ValueError): return bad("Bad request.")
    if li != cur_lock(c) or not S["locks_enabled"][li]: return bad("That lock is not open for you yet.")
    e = throttle(c, m["name"])
    if e: return bad(e)
    if norm(d.get("code", "")) == norm(content(c)[li]["code"]):
        open_lock(c, li, m["name"]); save()
        return ok("CLICK! The lock is open!", opened=True)
    note_wrong(c, m["name"]); save()
    return bad("The lock did not move. Check every fragment and the order of the code.")


def api_hint(d):
    c, m = who(d.get("t"))
    if not c: return bad("Please join your crew first.")
    e = guard(c)
    if e: return bad(e)
    li, j = int(d.get("lock", -1)), int(d.get("piece", -1))
    if li != cur_lock(c) or j not in my_pieces(c, m["name"], li): return bad("No hint available for that.")
    lk, p = c["locks"][li], content(c)[li]["pieces"][j]
    used = lk["hints"].get(str(j), 0)
    if used >= len(p["hints"]): return bad("No more hints for this piece.")
    cost = CFG["hint_costs"][min(used, len(CFG["hint_costs"]) - 1)]
    lk["hints"][str(j)] = used + 1; c["hints_used"] += 1
    hurt(c, -cost, scale=False)
    emit("hint", "%s asked for a hint" % c["name"], c["name"], "hint")
    save()
    return ok("Hint unlocked (the vault repaired %d%%)." % cost)


def api_help(d):
    c, m = who(d.get("t"))
    if not c: return bad("Please join your crew first.")
    if S["phase"] not in ("running", "police", "paused"): return bad("The heist has not started yet.")
    if c["help"]: return ok("HQ already knows you need help. Hang tight!")
    cl = cur_lock(c)
    c["help"] = {"at": now(), "t": gt(), "note": str(d.get("note", ""))[:140], "lock": (cl + 1) if cl is not None else 0, "by": m["name"]}
    emit("help", "%s is calling HQ for help" % c["name"], c["name"], "help")
    save()
    return ok("Help is on the way! A referee will come to you.")


def api_file(token, li, j):
    c, m = who(token)
    try: li, j = int(li), int(j)
    except ValueError: return None
    if not c or S["phase"] == "lobby" or not (0 <= li < NL and 0 <= j < NP): return None
    if c["locks"][li]["open"] is None and (li != cur_lock(c) or not S["locks_enabled"][li]): return None
    if j not in my_pieces(c, m["name"], li) and c["locks"][li]["open"] is None: return None
    return content(c)[li]["pieces"][j]["file"]


# ------------------------------------------------------------------ projector API
def api_board(since):
    blind = now() < S["blind_until"]
    rank = {c["id"]: i + 1 for i, c in enumerate(ranking())}
    crews = []
    for c in sorted(S["crews"].values(), key=lambda c: c["name"].lower()):
        cl = cur_lock(c); cracked = c["cracked_at"] is not None
        row = {"id": c["id"], "name": c["name"], "cracked": cracked, "size": len(active(c)),
               "online": sum(1 for m in active(c) if now() - m["seen"] < 10), "help": bool(c["help"]), "frozen": now() < c["pause_until"]}
        if not blind or cracked:
            row.update(integrity=integrity(c), locks=sum(1 for l in c["locks"] if l["open"] is not None), cur=cl, rank=rank[c["id"]],
                       leds=[l["open"] is not None for l in c["locks"]],
                       pieces=[str(j) in c["locks"][cl]["pieces"] for j in range(NP)] if cl is not None else [True] * NP)
        crews.append(row)
    evs = S["events"][-12:] if since < 0 else [e for e in S["events"] if e["id"] > since]
    if blind:
        evs = [e for e in evs if e["type"] not in SENSITIVE]
    win = S["crews"].get(S["winner"]) if S["winner"] else None
    podium = [c["name"] for c in ranking()[:3]] if S["phase"] == "over" and S["crews"] else []
    return dict(ok=True, phase=S["phase"], remaining=remaining(), dur=S["dur"], mult=S["mult"] if S["mult_until"] > now() else 1,
                mult_left=max(0, int(S["mult_until"] - now())), blind=max(0, int(S["blind_until"] - now())), scene=S["scene"],
                crews=crews, events=evs, seq=S["seq"], winner=win["name"] if win else None, podium=podium, nlocks=NL,
                police=max(0, int(S["police_until"] - now())) if S["phase"] == "police" else 0, event=CFG["event_name"])


# ------------------------------------------------------------------ admin API
def role_of(pw):
    if pw and pw == CFG["admin_password"]: return "admin"
    if pw and pw == CFG["referee_password"]: return "ref"
    return None


def crew_row(c):
    cl, t = cur_lock(c), now()
    cs = content(c); lk = c["locks"]
    row = {"id": c["id"], "name": c["name"], "pin": c["pin"], "integrity": integrity(c), "locks": sum(1 for l in lk if l["open"] is not None),
           "cur": cl, "cracked": c["cracked_at"], "hints": c["hints_used"], "wrong": c["wrong"], "frozen": max(0, int(c["pause_until"] - t)),
           "help": dict(c["help"], wait=int(t - c["help"]["at"])) if c["help"] else None,
           "since": int(gt() - c["last_progress"]) if S["phase"] in ("running", "police") else 0,
           "members": [{"name": m["name"], "active": m["active"], "online": t - m["seen"] < 10,
                        "pieces": [LABELS[j] for j in my_pieces(c, m["name"], cl)] if cl is not None else []} for m in c["members"]]}
    if cl is not None:
        row["lock_title"] = cs[cl]["title"]
        row["pieces"] = [{"idx": j, "label": LABELS[j], "role": cs[cl]["pieces"][j]["role"], "solved": str(j) in lk[cl]["pieces"],
                          "by": lk[cl]["pieces"].get(str(j), {}).get("by"), "owners": owners(c, cl, j), "used": lk[cl]["hints"].get(str(j), 0),
                          "hints": cs[cl]["pieces"][j]["hints"]} for j in range(NP)]
    return row


def api_admin_state(role):
    crews = [crew_row(c) for c in sorted(S["crews"].values(), key=lambda c: c["name"].lower())]
    queue = sorted((c for c in crews if c["help"]), key=lambda c: -c["help"]["wait"])
    return dict(ok=True, role=role, phase=S["phase"], remaining=remaining(), dur=S["dur"], mult=S["mult"] if S["mult_until"] > now() else 1,
                mult_left=max(0, int(S["mult_until"] - now())), blind=max(0, int(S["blind_until"] - now())), scene=S["scene"],
                crews=crews, queue=[c["id"] for c in queue], events=S["events"][-40:][::-1], audit=S["audit"][-60:][::-1],
                can_undo=bool(S["undo"]), settings={"duration": int(S["dur"] // 60), "police": S["police_s"],
                "yellow": CFG["stuck_yellow_minutes"], "red": CFG["stuck_red_minutes"]},
                locks=[{"title": t, "enabled": S["locks_enabled"][i]} for i, t in enumerate(lock_titles())],
                online=sum(1 for c in S["crews"].values() for m in active(c) if now() - m["seen"] < 10),
                url="http://%s:%d" % (ip_address(), CFG["port"]), winner=(S["crews"].get(S["winner"]) or {}).get("name"),
                total_players=sum(len(active(c)) for c in S["crews"].values()))


def lock_titles():
    if not S["crews"]:
        return [l["title"] for l in LV.build(1)]
    return [l["title"] for l in content(next(iter(S["crews"].values())))]


def api_solutions():
    out = []
    for c in sorted(S["crews"].values(), key=lambda c: c["name"].lower()):
        locks = []
        for li, l in enumerate(content(c)):
            locks.append({"title": l["title"], "kind": l["kind"], "code": l["code"], "code_help": l["code_help"],
                          "pieces": [{"label": LABELS[j], "role": p["role"], "answer": p["answer"], "owners": owners(c, li, j)}
                                     for j, p in enumerate(l["pieces"])]})
        out.append({"crew": c["name"], "locks": locks})
    return dict(ok=True, crews=out)


CREW_ACTIONS = {"hint", "tier_hint", "answer_help", "skip_lock", "unlock_piece", "damage", "freeze", "unfreeze", "member_toggle",
                "move_member", "rename_crew", "add_member", "delete_crew"}
REF_ACTIONS = {"hint", "tier_hint", "answer_help"}
UNDOABLE = {"skip_lock", "unlock_piece", "damage", "freeze", "unfreeze", "member_toggle", "move_member", "rename_crew"}


def inbox_add(c, text, kind="hq"):
    S["msg_seq"] += 1
    c["inbox"].append({"id": S["msg_seq"], "text": text, "kind": kind, "t": now()}); del c["inbox"][:-30]


def start_game():
    S["phase"] = "running"; S["elapsed"] = 0.0; S["run_at"] = now(); S["winner"] = None; S["first"] = {}
    for c in S["crews"].values():
        c["last_progress"] = 0.0
    emit("start", "THE HEIST BEGINS!", sfx="start")


def reset_progress(keep_crews=True):
    keep = S["crews"] if keep_crews else {}
    salt = secrets.token_hex(4)
    for c in keep.values():
        c.update(dmg=0.0, locks=[{"pieces": {}, "open": None, "hints": {}} for _ in range(NL)], hints_used=0, pause_until=0,
                 last_progress=0.0, help=None, wrong=0, cracked_at=None, inbox=[])
    dur, police = S["dur"], S["police_s"]
    nxt, tokens = S["next_id"], S["tokens"] if keep_crews else {}
    S.clear(); S.update(fresh())
    S.update(crews=keep, salt=salt, dur=dur, police_s=police, next_id=nxt, tokens=tokens)
    CONTENT.clear(); TRIES.clear()


def results_rows():
    rows = []
    for i, c in enumerate(ranking(), 1):
        per = {}
        for lk in c["locks"]:
            for v in lk["pieces"].values():
                per[v["by"]] = per.get(v["by"], 0) + 1
        ct = c["cracked_at"]
        rows.append([i, c["name"], ", ".join(m["name"] for m in c["members"]), sum(1 for l in c["locks"] if l["open"] is not None),
                     integrity(c), "yes" if ct is not None else "no", "%d:%02d" % (ct // 60, ct % 60) if ct is not None else "",
                     c["hints_used"], c["wrong"], "; ".join("%s=%d" % kv for kv in sorted(per.items()))])
    return rows


def results_csv():
    o = io.StringIO(); w = csv.writer(o)
    w.writerow(["rank", "crew", "members", "locks_opened", "integrity_%", "cracked", "crack_time", "hints_used", "wrong_attempts", "pieces_solved_by_member"])
    w.writerows(results_rows())
    return o.getvalue()


def archive(label):
    os.makedirs(RES_DIR, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    base = os.path.join(RES_DIR, "results_%s_%s" % (stamp, label))
    with open(base + ".csv", "w", encoding="utf-8", newline="") as f:
        f.write(results_csv())
    with open(base + ".json", "w", encoding="utf-8") as f:
        json.dump(S, f)


def parse_roster(text):
    n = 0
    for line in text.splitlines():
        line = line.strip()
        if not line: continue
        parts = re.split(r"\s*[:|;]\s*", line, maxsplit=1)
        name = parts[0].strip()[:30]
        if not name: continue
        members = [x for x in re.split(r"\s*,\s*", parts[1]) if x.strip()] if len(parts) > 1 else []
        c = find_crew(name) or new_crew(name)
        for m in members: add_member(c, m)
        n += 1
    return n


def snapshot_for_undo(c, label):
    S["undo"].append({"cid": c["id"], "snap": copy.deepcopy(c), "label": label}); del S["undo"][:-12]


def admin_do(role, d):
    a = d.get("action"); who_ = "admin" if role == "admin" else "referee"
    c = S["crews"].get(d.get("crew")) if d.get("crew") else None
    if a in CREW_ACTIONS and not c: return bad("Pick a crew first.")
    if role != "admin" and a not in REF_ACTIONS: return bad("Referees can only send hints and answer help requests.")
    text = str(d.get("text", "")).strip()[:300]
    if a in UNDOABLE: snapshot_for_undo(c, "%s on %s" % (a, c["name"]))
    # ---- crew actions
    if a == "hint":
        if not text: return bad("Write a message first.")
        cost = max(0, min(10, int(d.get("cost", 0))))
        if cost: hurt(c, -cost, scale=False)
        inbox_add(c, text, "hint"); c["help"] = None; audit(who_, "Hint to %s%s: %s" % (c["name"], " (-%d%%)" % cost if cost else "", text)); emit("hint", "HQ sent %s a hint" % c["name"], c["name"], "hint")
    elif a == "tier_hint":
        li, j, tier = int(d["lock"]), int(d["piece"]), int(d["tier"])
        if li != cur_lock(c) or not (0 <= j < NP): return bad("That piece is not current for this crew.")
        p = content(c)[li]["pieces"][j]; tier = max(1, min(len(p["hints"]), tier))
        c["locks"][li]["hints"][str(j)] = max(c["locks"][li]["hints"].get(str(j), 0), tier)
        cost = max(0, int(d.get("cost", 0)))
        if cost: hurt(c, -cost, scale=False)
        c["help"] = None; c["hints_used"] += 1
        inbox_add(c, "HQ unlocked hint %d for piece %s of Lock %d. Open your piece to read it!" % (tier, LABELS[j], li + 1), "hint")
        audit(who_, "Tier-%d hint to %s (piece %s, lock %d%s)" % (tier, c["name"], LABELS[j], li + 1, ", -%d%%" % cost if cost else ""))
        emit("hint", "HQ sent %s a hint" % c["name"], c["name"], "hint")
    elif a == "answer_help":
        if text: inbox_add(c, text, "hint")
        c["help"] = None; audit(who_, "Answered help request of %s" % c["name"])
    elif a == "skip_lock":
        li = cur_lock(c)
        if li is None: return bad("This crew already opened every lock.")
        open_lock(c, li, "HQ", skip=True); audit(who_, "Skipped Lock %d for %s" % (li + 1, c["name"]))
        inbox_add(c, "HQ opened Lock %d for you. Keep going!" % (li + 1))
    elif a == "unlock_piece":
        li, j = int(d["lock"]), int(d["piece"])
        if li != cur_lock(c): return bad("That lock is not current for this crew.")
        solve_piece(c, li, j, "HQ"); audit(who_, "Unlocked piece %s of Lock %d for %s" % (LABELS[j], li + 1, c["name"]))
    elif a == "damage":
        amt = max(-100.0, min(100.0, float(d.get("amount", 0))))
        hurt(c, amt, scale=False); progress(c) if amt > 0 else None; audit(who_, "%+g%% damage to %s" % (amt, c["name"]))
    elif a == "freeze":
        sec = max(5, min(600, int(d.get("seconds", 30)))); c["pause_until"] = now() + sec; audit(who_, "Froze %s for %ds" % (c["name"], sec))
    elif a == "unfreeze":
        c["pause_until"] = 0; audit(who_, "Unfroze %s" % c["name"])
    elif a == "member_toggle":
        m = next((m for m in c["members"] if m["name"] == d.get("member")), None)
        if not m: return bad("Unknown member.")
        m["active"] = not m["active"]; audit(who_, "%s marked %s in %s" % (m["name"], "present" if m["active"] else "absent", c["name"]))
    elif a == "move_member":
        dest = S["crews"].get(d.get("to")); m = next((m for m in c["members"] if m["name"] == d.get("member")), None)
        if not dest or not m: return bad("Pick a member and a destination crew.")
        c["members"].remove(m); add_member(dest, m["name"])
        for tok, v in S["tokens"].items():
            if v == [c["id"], m["name"]]: S["tokens"][tok] = [dest["id"], m["name"]]
        audit(who_, "Moved %s from %s to %s" % (m["name"], c["name"], dest["name"]))
    elif a == "rename_crew":
        if not text or find_crew(text): return bad("Choose a new unique name.")
        audit(who_, "Renamed crew %s to %s" % (c["name"], text)); c["name"] = text[:30]
    elif a == "add_member":
        if not add_member(c, text): return bad("Enter a name.")
        audit(who_, "Added %s to %s" % (text, c["name"]))
    elif a == "delete_crew":
        if S["phase"] != "lobby": return bad("Crews can only be deleted before the start.")
        del S["crews"][c["id"]]; audit(who_, "Deleted crew %s" % c["name"])
    # ---- game controls
    elif a == "start":
        if S["phase"] != "lobby": return bad("The game already started.")
        if not S["crews"]: return bad("Create at least one crew first (Crews tab).")
        start_game(); audit(who_, "Game started")
    elif a == "pause":
        if S["phase"] != "running": return bad("Only a running game can be paused.")
        S["elapsed"] = gt(); S["run_at"] = None; S["phase"] = "paused"; emit("pause", "Game paused by HQ", sfx="none"); audit(who_, "Paused")
    elif a == "resume":
        if S["phase"] != "paused": return bad("Nothing to resume.")
        S["run_at"] = now()
        if S["winner"]: S["phase"] = "police"; S["police_until"] = now() + S["police_left"]
        else: S["phase"] = "running"
        emit("resume", "Game resumed", sfx="start"); audit(who_, "Resumed")
    elif a == "end":
        finish("ended by HQ"); audit(who_, "Ended the game")
    elif a == "add_time":
        S["dur"] += int(d.get("minutes", 5)) * 60; audit(who_, "%+d minutes" % int(d.get("minutes", 5)))
    elif a == "settings":
        if S["phase"] == "lobby": S["dur"] = max(60, int(d.get("duration", S["dur"] // 60)) * 60)
        S["police_s"] = max(10, int(d.get("police", S["police_s"]))); audit(who_, "Settings changed")
    elif a == "x2":
        S["mult"] = 2; S["mult_until"] = now() + max(10, int(d.get("seconds", 60))); emit("x2", "DOUBLE DAMAGE is on!", sfx="x2"); audit(who_, "Double damage")
    elif a == "blind":
        S["blind_until"] = now() + max(10, int(d.get("seconds", 120))); emit("blind", "BLACKOUT! The scoreboard goes dark...", sfx="blind"); audit(who_, "Blackout")
    elif a == "siren":
        emit("siren", "ALARM! The police are close!", sfx="siren"); audit(who_, "Siren")
    elif a == "meme":
        imgs = [f for f in os.listdir(os.path.join(HERE, "memes"))] if os.path.isdir(os.path.join(HERE, "memes")) else []
        imgs = [f for f in imgs if f.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))]
        emit("meme", random.choice(MEMES), sfx="meme", img="/memes/" + random.choice(imgs) if imgs else None); audit(who_, "Meme drop")
    elif a == "broadcast":
        if not text: return bad("Write a message first.")
        S["msg_seq"] += 1; S["broadcasts"].append({"id": S["msg_seq"], "text": text, "kind": "broadcast", "t": now()}); del S["broadcasts"][:-20]
        emit("announce", text, sfx="hint", banner=True); audit(who_, "Broadcast: " + text)
    elif a == "scene":
        name = d.get("name")
        if name not in ("vaults", "leaderboard", "spotlight", "announce", "podium"): return bad("Unknown scene.")
        S["scene"] = {"name": name, "crew": d.get("crew"), "text": text}; audit(who_, "Projector scene: " + name)
    elif a == "lock_enable":
        li = int(d["lock"]); S["locks_enabled"][li] = bool(d.get("enabled")); audit(who_, "Lock %d %s" % (li + 1, "opened to crews" if d.get("enabled") else "held by HQ"))
    elif a == "import_roster":
        n = parse_roster(str(d.get("text", ""))); audit(who_, "Imported %d crews" % n)
    elif a == "add_crew":
        if not text or find_crew(text): return bad("Choose a unique crew name.")
        new_crew(text); audit(who_, "Created crew " + text)
    elif a == "reset_progress":
        archive("before_reset"); reset_progress(True); audit(who_, "Progress reset (results saved)")
    elif a == "new_group":
        archive("end_of_group"); reset_progress(False); audit(who_, "New group - everything cleared (results saved)")
    elif a == "undo":
        if not S["undo"]: return bad("Nothing to undo.")
        u = S["undo"].pop(); S["crews"][u["cid"]] = u["snap"]; c = u["snap"]
        if S["winner"] == c["id"] and c["cracked_at"] is None:
            S["winner"] = None
            if S["phase"] == "police": S["phase"] = "running"
        audit(who_, "UNDO: " + u["label"])
    else:
        return bad("Unknown action.")
    save()
    return ok("Done.")


# ------------------------------------------------------------------ pages
def slips_html():
    base = "http://%s:%d" % (ip_address(), CFG["port"])
    cards = "".join("<div class=s><h2>%s</h2><p>Open: <b>%s</b></p><p>Crew PIN: <b class=p>%s</b></p><p>Agents: %s</p></div>" % (
        escape(c["name"]), base, c["pin"], escape(", ".join(m["name"] for m in c["members"])) or "-") for c in sorted(S["crews"].values(), key=lambda c: c["name"].lower()))
    return ("<!doctype html><meta charset=utf-8><title>Crew slips</title><style>body{font-family:sans-serif}.g{display:grid;grid-template-columns:1fr 1fr;gap:10px}"
            ".s{border:2px dashed #888;padding:12px;break-inside:avoid}h2{margin:0 0 6px}.p{font-size:30px;letter-spacing:4px}</style>"
            "<h1>%s - crew slips (cut along the dashed lines)</h1><div class=g>%s</div>" % (CFG["event_name"], cards))


def static_file(base, name):
    p = os.path.join(base, os.path.basename(name))
    return p if os.path.isfile(p) else None


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass

    def out(self, body, code=200, ct="application/json", extra=None):
        b = body if isinstance(body, bytes) else body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ct + ("; charset=utf-8" if ct.startswith(("text", "application/json")) else ""))
        self.send_header("Content-Length", str(len(b))); self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def file(self, path, download=None):
        ct = mimetypes.guess_type(path)[0] or "application/octet-stream"
        self.out(open(path, "rb").read(), ct=ct, extra={"Content-Disposition": 'attachment; filename="%s"' % download} if download else None)

    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; p = unquote(u.path)
        try:
            with LOCK:
                tick()
                r = self.route_get(p, q)
            if r is not None: self.out(r)
        except Exception as e:
            import traceback; traceback.print_exc(); self.out({"ok": False, "msg": "Server error: %s" % e}, 500)

    def route_get(self, p, q):
        pages = {"/": "player.html", "/board": "board.html", "/admin": "admin.html", "/ref": "admin.html"}
        if p in pages: self.file(os.path.join(WEB, pages[p])); return None
        if p == "/ping": self.out("ok", ct="text/plain"); return None
        if p.startswith("/web/"):
            f = static_file(WEB, p[5:])
            if f: self.file(f)
            else: self.out("not found", 404, "text/plain")
            return None
        for folder in ("sounds", "memes"):
            if p.startswith("/%s/" % folder):
                f = static_file(os.path.join(HERE, folder), p.split("/", 2)[2])
                if f: self.file(f)
                else: self.out("not found", 404, "text/plain")
                return None
        if p in ("/logo.png", "/logo.jpg", "/logo.svg"):
            f = static_file(HERE, p[1:])
            if f: self.file(f)
            else: self.out("not found", 404, "text/plain")
            return None
        if p.startswith("/files/"):
            parts = p.split("/")
            f = api_file(parts[2], parts[3], parts[4]) if len(parts) == 5 else None
            if f: self.out(f[1].encode("utf-8"), ct="text/x-python", extra={"Content-Disposition": 'attachment; filename="%s"' % f[0]})
            else: self.out("not found", 404, "text/plain")
            return None
        if p in ("/export", "/slips"):
            if role_of(q.get("pw")) != "admin": self.out("Admin password required", 403, "text/plain"); return None
            if p == "/slips": self.out(slips_html(), ct="text/html")
            else: self.out(results_csv(), ct="text/csv", extra={"Content-Disposition": 'attachment; filename="results.csv"'})
            return None
        if p == "/api/public": return api_public()
        if p == "/api/me": return api_me(q.get("t"))
        if p == "/api/board": return api_board(int(q.get("since", -1)))
        if p == "/api/sounds":
            d = os.path.join(HERE, "sounds"); out = {}
            for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
                m = re.match(r"^([a-z]+)[_\-]?\d*\.(mp3|wav|ogg|m4a)$", f.lower())
                if m: out.setdefault(m.group(1), []).append("/sounds/" + f)
            return dict(ok=True, sounds=out)
        if p.startswith("/api/admin/"):
            role = role_of(q.get("pw"))
            if not role: return bad("Wrong password.", auth=False)
            if p == "/api/admin/state": return api_admin_state(role)
            if p == "/api/admin/solutions": return api_solutions()
        self.out({"ok": False, "msg": "not found"}, 404); return None

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            d = json.loads(self.rfile.read(n) or b"{}") if n else {}
            p = urlparse(self.path).path
            with LOCK:
                tick()
                fn = {"/api/join": api_join, "/api/piece": api_piece, "/api/code": api_code, "/api/hint": api_hint, "/api/help": api_help}.get(p)
                if fn: r = fn(d)
                elif p == "/api/admin":
                    role = role_of(d.get("pw")); r = admin_do(role, d) if role else bad("Wrong password.", auth=False)
                else: r = bad("not found")
            self.out(r)
        except Exception as e:
            import traceback; traceback.print_exc(); self.out({"ok": False, "msg": "Server error: %s" % e}, 500)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128
    allow_reuse_address = True


# ------------------------------------------------------------------ demo bots
def demo_loop():
    with LOCK:
        S.update(fresh()); S["dur"] = 600; S["police_s"] = 20; CONTENT.clear()
        skills = {}
        for name, mem in [("Falcons", ["Sara", "Omar", "Lina"]), ("404 Team", ["Yassine", "Hiba", "Adam"]), ("Byte Bandits", ["Rim", "Anas", "Nour"]),
                          ("Null Pointers", ["Ilyas", "Meryem", "Zaid"]), ("Pixel Pirates", ["Salma", "Hamza", "Aya"])]:
            c = new_crew(name, mem); skills[c["id"]] = random.uniform(.7, 1.3)
            for m in c["members"]: m["seen"] = now() + 10 ** 9
        start_game(); save()
    while True:
        time.sleep(1.2)
        with LOCK:
            tick()
            if S["phase"] not in ("running", "police"): continue
            for c in S["crews"].values():
                if c["cracked_at"] is not None: continue
                if c["help"] and now() - c["help"]["at"] > 25:
                    c["help"] = None
                if random.random() < .045 * skills[c["id"]]:
                    li = cur_lock(c)
                    if li is None: continue
                    todo = [j for j in range(NP) if str(j) not in c["locks"][li]["pieces"]]
                    if todo:
                        j = random.choice(todo); o = owners(c, li, j)
                        solve_piece(c, li, j, o[0] if o else "bot")
                    else:
                        open_lock(c, li, "bot")
                elif not c["help"] and random.random() < .004:
                    c["help"] = {"at": now(), "t": gt(), "note": "We are stuck!", "lock": (cur_lock(c) or 0) + 1, "by": "bot"}
                    emit("help", "%s is calling HQ for help" % c["name"], c["name"], "help")
            save()


def main():
    load()
    if DEMO and os.path.exists(STATE_PATH): os.remove(STATE_PATH)
    port = CFG["port"]; ip = ip_address()
    srv = Server(("0.0.0.0", port), H)
    if DEMO: threading.Thread(target=demo_loop, daemon=True).start()
    print("\n  ==== %s - %s %s====" % (CFG["event_name"].upper(), CFG["club_name"], "(DEMO MODE) " if DEMO else ""))
    print("  Players open   : http://%s:%d" % (ip, port))
    print("  Projector      : http://localhost:%d/board" % port)
    print("  Admin          : http://localhost:%d/admin   (password: %s)" % (port, CFG["admin_password"]))
    print("  Referee        : http://%s:%d/ref     (password: %s)" % (ip, port, CFG["referee_password"]))
    print("  Stop with Ctrl+C. Progress is saved automatically.\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n  Bye!")


if __name__ == "__main__":
    main()
