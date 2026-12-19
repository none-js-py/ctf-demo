# OPERATION VAULT - Level 1: Explorers
**Algorithmics Agadir - first CTF - Sunday 27 December 2026**

A team heist game for Python Junior L1 students. Each crew of 3 (2 to 4 also works) cracks a digital vault
projected on the wall. Every student works on **their own laptop** on **their own piece** of each puzzle,
and the crew can only open a lock by combining everyone's fragments.

This folder is the finished Level 1. Levels 2, 3 and 4 will plug into the same engine later.

---

## 1. What is in this folder

| File / folder | What it is |
|---|---|
| `ctf.py` | The server. You run this one file on your PC. |
| `level1.py` | All Level 1 puzzles, texts and hints. Edit this to change content. |
| `config.json` | Passwords, timings, colours, club name. |
| `web/` | The 4 screens: players, projector, admin, referee. |
| `check_laptop.py` | Run on every student laptop before the event. |
| `verify_puzzles.py` | Run after editing `level1.py` to prove the puzzles still work. |
| `sounds/`, `memes/` | Drop your own funny sounds and meme images here (optional). |
| `logo.png` | Put the club logo here (optional, see section 9). |
| `results/` | Created automatically: results of every game as CSV. |

Nothing needs to be installed except **Python 3.8 or newer** on your PC (no pip, no internet).

---

## 2. The idea in one minute

* The vault has **4 locks**: *The Front Door*, *The Corridor*, *The Library*, *The Vault Door*.
* Every lock has **3 pieces (A, B, C)**. Each student gets their own piece as a small Python file to
  download, complete (a few `TODO` lines), and run. The program prints a **fragment**.
* The crew combines the fragments into the **lock code**. The four locks use four teamwork styles:

| Lock | Style | How teamwork is forced |
|---|---|---|
| 1 The Front Door | Split key | Each agent finds one part. The code is A-B-C joined. |
| 2 The Corridor | Relay | A's number is needed by B, B's number is needed by C. |
| 3 The Library | Shared secret | B finds the key that A needs to read the message; C counts treasures. |
| 4 The Vault Door | Final calculation | The code is **(A + B) x C**: the crew must calculate it together. |

* **Every crew gets different data and different answers** (generated from the crew's name), so shouting an
  answer across the room does not help another crew. Only the method helps.
* Damage: each piece = 5%, each lock = 10% extra, first crew to open a lock gets +3% (first breach).
  Hints repair the vault (1%, 2%, 4%). Opening all 4 locks **cracks the vault: that crew wins everything**.
  Then a 3-minute **police countdown** lets the others fight for 2nd and 3rd place.
* If time runs out first, the crew with the most damage wins (ties: whoever got there first).
* A crew can still win after using hints: they only lose a few percent.
* If a crew has 2 or 4 agents, pieces are shared out automatically (and re-shared if you mark someone absent).

---

## 3. Equipment checklist

**Hardware**
- [ ] Your PC (Windows), plugged into power. It runs the server **and** drives the projector.
- [ ] The Wi-Fi router, switched on, with its Wi-Fi name and password written on the board.
- [ ] One Ethernet cable: plug your PC into the router (more stable than Wi-Fi). If you cannot, Wi-Fi works too.
- [ ] Projector (HDMI cable + adapter if needed) **with the speakers connected** and volume tested.
- [ ] One laptop per student (charged), plus 3 or 4 spare laptops.
- [ ] Extension cords, printed PIN slips (section 6), pens and paper for the crews.

**Software (on the student laptops)**
- [ ] Python 3.10+ and **IDLE** (comes with Python) or **Thonny** (thonny.org, friendlier for beginners).
- [ ] Nothing else for Level 1.

---

## 4. Network setup for beginners

A **local network** just means every device is connected to the same router. They can talk to each other
even with no internet. Your PC will be the *server* and the students' laptops will be the *clients*.

1. Plug the router in. Connect your PC to it with the Ethernet cable (or join its Wi-Fi).
2. Make every student laptop join the router's Wi-Fi. Internet is **not needed**.
3. Start the server (section 5). It prints an address such as `http://192.168.1.25:8000`. That is the
   address of your PC on the router. **Write it on the board.**
4. Students type that address in a browser. They see the join screen.

**Windows firewall (the #1 problem):** the first time you run the server, Windows asks if Python may use the
network. Tick **Private networks** and click *Allow*. If students cannot connect later:
Windows Settings > Network > your connection > set the network profile to **Private**.

**If the printed address looks wrong** (for example `127.0.0.1`): open a terminal, type `ipconfig`, and use the
*IPv4 Address* of your Ethernet or Wi-Fi adapter, followed by `:8000`.

---

## 5. Starting the server

1. Install Python from python.org. **Tick "Add Python to PATH"** on the first screen.
2. Put this whole folder on your PC, for example `C:\Vault`.
3. Open a terminal in the folder (in File Explorer type `cmd` in the address bar, press Enter).
4. Run:

```
python ctf.py
```
(If that says "not found", try `py ctf.py`.)

It prints four addresses:

| Who | Address |
|---|---|
| Players | `http://YOUR-IP:8000` |
| **Projector** (open on your PC, press F11) | `http://localhost:8000/board` |
| **Admin** (you) | `http://localhost:8000/admin` (password in `config.json`, default `admin2026`) |
| Referees (phone or tablet) | `http://YOUR-IP:8000/ref` (default password `referee2026`) |

**Change both passwords in `config.json` before the event.** Stop the server with `Ctrl+C`. Progress is saved
after every action; if the server or PC restarts, start it again and the game resumes (paused).

### Try it alone first: demo mode
```
python ctf.py --demo
```
Five bot crews play a fake 10-minute heist on their own. Open `/board` and `/admin` to see everything working and
to test the projector, the sound and the admin buttons. Demo mode saves to a separate file and never touches the real event.

---

## 6. Before the event

**A week before**
1. Run `python verify_puzzles.py` (proves all puzzles work). Run `python ctf.py --demo` and play with the admin panel.
2. Decide the crews (mix stronger and weaker students). Write the roster in this format:
   ```
   Falcons: Sara, Omar, Lina
   404 Team: Yassine, Hiba, Adam
   ```
3. Put the club **logo.png** in the folder and set the colours (section 9). Add your own sounds/memes (optional).

**The day before**
4. Install Python + IDLE/Thonny on every student laptop. Run on each laptop:
   ```
   python check_laptop.py 192.168.1.25
   ```
   (use your server's address). It says **ALL GOOD** or tells you exactly what is missing.
5. Test the projector sound and the Wi-Fi with 3 or 4 laptops at once.

**Morning of the event, for each group**
6. Start `python ctf.py`. In **Admin > Crews**, paste the roster of the group and click *Import crews*.
7. Click **Print PIN slips**. Cut them out: each crew gets one slip with the address and its 4-digit PIN.
8. Open the projector page, click once on it (this enables sound), press F11.

---

## 7. Running one group (2 hours)

| Time | What you do |
|---|---|
| -15 min | Students sit, join the Wi-Fi, open the address, **join with their crew, name and PIN**. The projector shows "x / y online". |
| 0:00 | 10-minute briefing (script below). |
| 0:10 | Press **START THE HEIST** in the admin panel. The timer, horn and vaults come alive. |
| 0:10 - 1:50 | Referees walk around. Answer the help queue. Trigger fun events. |
| Crack or 1:50 | Police countdown, then podium. Results are saved to `results/` automatically. |
| After | Download the CSV. Click **New group** before the next group arrives. |

**Briefing script (2 minutes is enough)**
1. "You are a crew of agents. You each have your own laptop and your own piece. Nobody can win alone."
2. "Click *Download* to get your Python file, open it in IDLE or Thonny, finish the `TODO` lines, run it."
3. "The program prints your fragment. Type it in the box. Then **talk** to your crew: tell them your fragment."
4. "When you have everything, type the lock code. Opening locks and solving pieces damages the vault."
5. "Stuck? Press *I need a hint* (costs a little) or *Call HQ*. Be kind to each other and no sharing answers between crews."

The default length is 100 minutes of play. Change it in **Admin > Control > Timing** (before starting) or `config.json`.

---

## 8. The control room (admin panel)

**Dashboard** shows one card per crew: vault integrity, current lock, which agent holds which piece and whether it is
solved, who is online, hints used, wrong attempts. A crew with no progress for **10 minutes turns yellow, 15 minutes red**
(change in `config.json`). Crews calling for help appear in a **help queue** at the top.

Click **Hints & actions** on a crew to:
- send a **pre-written hint** for any piece (tier 1, 2 or 3), free or with the normal vault repair cost (hover to read it);
- send a **custom message** that pops up on that crew's laptops;
- **skip the lock**, **unlock one piece**, add or remove vault damage, **freeze** a crew for 30 s;
- mark an agent **absent** (their pieces are shared out), move an agent to another crew, add a late agent;
- **undo** your last change to that crew.

**Control tab:** double damage (60 s), **blackout** (2 min, the projector and the data it receives hide all scores:
perfect for a dramatic finish), siren, **meme drop**, broadcast message to every screen, projector scenes
(vaults / leaderboard / spotlight on one crew / big announcement / podium), hold or release a lock, add or remove time,
end now, reset, new group.

**Solutions tab:** the full answer sheet for every crew (they all differ). Keep it private.

**Referee view** (`/ref`, other password): only the dashboard, help queue, hints and the solutions sheet.
Give it to your helpers on phones or tablets; they cannot break the game.

**Referee rules of thumb**
- First ask the crew: "What does your program print? What did you expect?" Make them explain.
- Prefer sending hint 1, then 2. Hint 3 is almost the answer: use it when a crew has been stuck 10+ minutes.
- Remind them that the **fragments must be shared by talking**: if an agent says "my piece does not work", the problem is often a missing number from a teammate.
- A crew that falls behind can be helped with **Skip lock** so nobody stays at zero.

---

## 9. Branding, sounds, memes

* **Logo:** save it as `logo.png` (or `.jpg` / `.svg`) next to `ctf.py`. It appears on the projector.
* **Colours and names:** edit `config.json`: `event_name`, `club_name`, `accent` (main colour), `gold` (highlight).
  Reload the pages.
* **Sounds:** the projector makes synthesized effects by default. Put your own `.mp3` files in `sounds/`
  (see `sounds/README.txt` for the names). **Memes:** images in `memes/` appear on the *Meme drop* button.
  Use only material you have the right to use.

---

## 10. Editing the puzzles

All Level 1 content is in `level1.py`: story texts, word lists, sentences, the starter code, and the 3 hints per piece.
After any edit run:

```
python verify_puzzles.py
```
It builds 300 different crews and checks that every starter file runs, that following the hints produces the stored
answer, and that every lock code matches. Rules to keep: 3 pieces per lock, answers and codes are text, starter files are plain ASCII,
and a hint that starts with `Replace 'pass' with` must really contain the code to paste (the verifier uses it).

---

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| Students cannot open the address | Same Wi-Fi? Firewall allowed on **Private**? Right address (`ipconfig`)? Server still running? |
| "Wrong crew or PIN" | PIN is on the slip. Roster names are case-insensitive. Check the crew chosen in the list. |
| A student's name is not in the list | They choose "My name is not in the list" and type it; they are added to the crew. |
| A student left or is absent | Admin > crew > mark absent. Pieces are re-shared automatically. |
| Student closed the browser | Join again with the same crew, name and PIN: progress is kept. |
| Server crashed or PC restarted | Run `python ctf.py` again. The game is restored **paused**: click *Resume*. |
| No sound on the projector | Click once on the projector page. Check the PC volume and the HDMI output. |
| A crew is stuck on the last lock and time is nearly up | Send hints, or *Skip lock* if you want them to finish. |
| Port already in use | Close the other window running `ctf.py`, or change `port` in `config.json`. |

---

## 12. Student quick start (print one per table)

1. Connect to the Wi-Fi. Open the address on your slip in a browser.
2. Choose your crew, your name, type your PIN, press **Join**.
3. Press **Download** under your piece. Open the file with **IDLE** (right-click > Edit with IDLE) or **Thonny**.
4. Finish the lines marked `TODO`. Run the program (F5 in IDLE, green arrow in Thonny).
5. Type the **fragment** it prints into the website. Tell your crew!
6. When the crew has all fragments, type the **lock code**. Four locks open the vault.

Good luck, agents!
