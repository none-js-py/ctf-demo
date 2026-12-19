#!/usr/bin/env python3
"""Operation Vault - laptop check. Run on EVERY student laptop before the event:

    python check_laptop.py 192.168.1.25          (use the address printed by ctf.py)

It prints ALL GOOD, or tells you exactly what is missing."""
import contextlib, io, os, sys, tempfile, urllib.request

problems, notes = [], []
print("\n  OPERATION VAULT - laptop check\n  ------------------------------")

v = sys.version_info
print("  Python version : %d.%d.%d" % v[:3])
if v < (3, 8):
    problems.append("Python is too old. Install Python 3.10 or newer from python.org (tick 'Add Python to PATH').")

try:
    import idlelib, tkinter                     # noqa: F401  (IDLE editor + Thonny need tkinter)
    print("  Editor (IDLE)  : available")
except Exception:
    problems.append("IDLE / tkinter is missing. Re-run the Python installer and tick 'tcl/tk and IDLE'. Or install Thonny (thonny.org).")

try:
    path = os.path.join(tempfile.gettempdir(), "vault_check.py")
    with open(path, "w") as f:
        f.write("print(40 + 2)\n")
    ns = {}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(open(path).read(), path, "exec"), ns)
    os.remove(path)
    print("  Run a script   : works")
except Exception as e:
    problems.append("Cannot create or run a Python file here (%s)." % e)

if len(sys.argv) > 1:
    host = sys.argv[1].replace("http://", "").strip("/")
    if ":" not in host:
        host += ":8000"
    try:
        body = urllib.request.urlopen("http://%s/ping" % host, timeout=4).read().decode()
        print("  Game server    : reachable (%s)" % host)
        if body.strip() != "ok":
            problems.append("The address answered, but it is not the Vault server.")
    except Exception as e:
        problems.append("Cannot reach the game server at %s (%s). Is this laptop on the event Wi-Fi? Is the server running?" % (host, e))
else:
    notes.append("Tip: add the server address to test the network, e.g.  python check_laptop.py 192.168.1.25")

print()
if problems:
    print("  PROBLEMS FOUND:")
    for p in problems:
        print("   - " + p)
else:
    print("  ALL GOOD - this laptop is ready!")
for n in notes:
    print("  " + n)
print()
if sys.platform.startswith("win"):
    input("  Press Enter to close...")
