#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RIGHT HAND OF THE SUN // FLAREON  --  terminal vault
Run with:  python flareon_vault.py
No external dependencies (Python standard library only).

Passwords are stored only as salted PBKDF2 hashes below, never in plain text,
so opening this file does not reveal them.
3 wrong attempts .....: self-destructs the vault.

NOTE: self-destruct only deletes the vault's OWN data file
(.flareon_vault.json). It never touches other files on your PC.
"""

import os
import sys
import json
import time
import getpass
import subprocess

# ---- paths ----
BASE = os.path.dirname(os.path.abspath(__file__))
VAULT_FILE = os.path.join(BASE, ".flareon_vault.json")

import hashlib
import binascii

# Passwords are NOT stored here. Only salted PBKDF2 hashes are, so reading this
# file does not reveal the password. To change a password, see set_password.py.
_SALT = "057cb8f2d2f8561df0799b7af69ab31c"
_ITER = 200000
_UNLOCK_HASH  = "63ea07c4e332261e8f0f941ea6ede88f8b816a497e2cc9dd1216e32a2cac125e"
_DESTROY_HASH = "b78253476263774859b5a31ff10f5d21c07c2e22a096b60b1f95d7e24b72b597"

def _hash_pw(pw):
    return binascii.hexlify(
        hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"),
                            binascii.unhexlify(_SALT), _ITER)
    ).decode()

def is_unlock(pw):
    return _hash_pw(pw) == _UNLOCK_HASH

def is_destroy(pw):
    return _hash_pw(pw) == _DESTROY_HASH

# Tamper-lock. While this is "UNSEALED" the self-check is OFF so the file runs
# normally. Run  python seal_vault.py  once to lock it: after that, ANY edit to
# this file makes it self-destruct (deletes itself + the vault) instead of opening.
_SELF_HASH = "UNSEALED"

MAX_ATTEMPTS = 3

# folder that the "run" command jumps to before launching a program
PROGRAMS_DIR = os.path.join(os.path.expanduser("~"), "Documents", "1")

# ---- ANSI colors (truecolor) ----
def _enable_ansi_windows():
    if os.name == "nt":
        try:
            import ctypes
            k = ctypes.windll.kernel32
            k.SetConsoleMode(k.GetStdHandle(-11), 7)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
        except Exception:
            os.system("")  # fallback: enable VT on modern terminals

CYAN   = "\033[38;2;45;240;255m"
CYANd  = "\033[38;2;26;169;189m"
CYANdd = "\033[38;2;11;127;140m"
WHITE  = "\033[38;2;235;255;255m"
RED    = "\033[38;2;255;43;78m"
AMBER  = "\033[38;2;255;179;71m"
BLUE   = "\033[38;2;32;78;200m"   # dark blue
BOLD   = "\033[1m"
RESET  = "\033[0m"
CLEAR  = "\033[2J\033[H"

def c(txt, col):
    return col + txt + RESET

def slow(txt, col=CYANd, d=0.012, nl=True):
    for ch in txt:
        sys.stdout.write(col + ch + RESET)
        sys.stdout.flush()
        time.sleep(d)
    if nl:
        sys.stdout.write("\n")
    sys.stdout.flush()

# ---- storage ----
def load_vault():
    try:
        with open(VAULT_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"files": [], "attempts": 0}

def save_vault(v):
    try:
        with open(VAULT_FILE, "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(c("  ! could not write vault: %s" % e, RED))

def nuke_vault_file():
    try:
        if os.path.exists(VAULT_FILE):
            os.remove(VAULT_FILE)
    except Exception:
        pass

def compute_self_hash():
    """Hash this file, ignoring the _SELF_HASH line itself."""
    try:
        with open(os.path.abspath(__file__), "r", encoding="utf-8") as f:
            src = f.read()
    except Exception:
        return None
    out = []
    for ln in src.split("\n"):
        if ln.startswith("_SELF_HASH"):
            out.append('_SELF_HASH = "UNSEALED"')
        else:
            out.append(ln)
    return hashlib.sha256("\n".join(out).encode("utf-8")).hexdigest()

def tamper_destruct():
    """The file was modified: wipe the vault AND delete this script."""
    nuke_vault_file()
    print(CLEAR, end="")
    print()
    for line in [
        ">> TAMPER DETECTED",
        ">> THIS FILE HAS BEEN MODIFIED",
        ">> SEALING FAILED - ENGAGING SELF-DESTRUCT",
    ]:
        slow(line, RED, 0.012)
    print()
    time.sleep(0.3)
    for line in [
        "    _____ _    __  __ ____  _____ ____  _____ ____",
        "   |_   _/ \\  |  \\/  |  _ \\| ____|  _ \\| ____|  _ \\",
        "     | |/ _ \\ | |\\/| | |_) |  _| | |_) |  _| | | | |",
        "     | / ___ \\| |  | |  __/| |___|  _ <| |___| |_| |",
        "     |_/_/   \\_\\_|  |_|_|   |_____|_| \\_\\_____|____/",
    ]:
        print(c(line, RED + BOLD)); time.sleep(0.05)
    print()
    slow("   wiping vault ................. DESTROYED", RED, 0.008)
    slow("   erasing program ............. DESTROYED", RED, 0.008)
    try:
        os.remove(os.path.abspath(__file__))
    except Exception:
        pass
    print()
    slow("   the vault defended itself. it is gone.", RED, 0.012)
    print(RESET)
    sys.exit(1)

def check_integrity():
    """If the file is sealed and no longer matches its seal, self-destruct."""
    if _SELF_HASH == "UNSEALED":
        return  # not sealed; protection disabled
    current = compute_self_hash()
    if current is not None and current != _SELF_HASH:
        tamper_destruct()

def resolve_path(p):
    """Find a file by trying it as-is, relative to CWD, to the script, and ~."""
    p = p.strip().strip('"').strip("'")
    p = os.path.expanduser(p)
    candidates = [
        p,
        os.path.join(os.getcwd(), p),
        os.path.join(BASE, p),
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    return None

def resolve_dir(target):
    """Resolve a folder, allowing short names like 'user', 'desktop', 'downloads'."""
    home = os.path.expanduser("~")
    t = target.strip().strip('"').strip("'")
    key = t.lower()
    shortcuts = {
        "~": home, "home": home, "user": home, "me": home,
        "users": os.path.dirname(home),
        "desktop": os.path.join(home, "Desktop"),
        "documents": os.path.join(home, "Documents"),
        "docs": os.path.join(home, "Documents"),
        "downloads": os.path.join(home, "Downloads"),
        "dl": os.path.join(home, "Downloads"),
        "pictures": os.path.join(home, "Pictures"),
        "pics": os.path.join(home, "Pictures"),
        "music": os.path.join(home, "Music"),
        "videos": os.path.join(home, "Videos"),
    }
    candidates = []
    if key in shortcuts:
        candidates.append(shortcuts[key])
    candidates.append(os.path.expanduser(t))          # absolute / relative / ~
    candidates.append(os.path.join(os.getcwd(), t))   # relative to current folder
    candidates.append(os.path.join(home, t))          # under the user folder
    for cand in candidates:
        if os.path.isdir(cand):
            return cand
    return None

# ---- banner (ANSI Shadow font, wraps to terminal width) ----
_SH = {
"A":[" █████╗ ","██╔══██╗","███████║","██╔══██║","██║  ██║","╚═╝  ╚═╝"],
"B":["██████╗ ","██╔══██╗","██████╔╝","██╔══██╗","██████╔╝","╚═════╝ "],
"C":[" ██████╗","██╔════╝","██║     ","██║     ","╚██████╗"," ╚═════╝"],
"D":["██████╗ ","██╔══██╗","██║  ██║","██║  ██║","██████╔╝","╚═════╝ "],
"E":["███████╗","██╔════╝","█████╗  ","██╔══╝  ","███████╗","╚══════╝"],
"F":["███████╗","██╔════╝","█████╗  ","██╔══╝  ","██║     ","╚═╝     "],
"G":[" ██████╗ ","██╔════╝ ","██║  ███╗","██║   ██║","╚██████╔╝"," ╚═════╝ "],
"H":["██╗  ██╗","██║  ██║","███████║","██╔══██║","██║  ██║","╚═╝  ╚═╝"],
"I":["██╗","██║","██║","██║","██║","╚═╝"],
"L":["██╗     ","██║     ","██║     ","██║     ","███████╗","╚══════╝"],
"N":["███╗   ██╗","████╗  ██║","██╔██╗ ██║","██║╚██╗██║","██║ ╚████║","╚═╝  ╚═══╝"],
"O":[" ██████╗ ","██╔═══██╗","██║   ██║","██║   ██║","╚██████╔╝"," ╚═════╝ "],
"R":["██████╗ ","██╔══██╗","██████╔╝","██╔══██╗","██║  ██║","╚═╝  ╚═╝"],
"S":["███████╗","██╔════╝","███████╗","╚════██║","███████║","╚══════╝"],
"T":["████████╗","╚══██╔══╝","   ██║   ","   ██║   ","   ██║   ","   ╚═╝   "],
"U":["██╗   ██╗","██║   ██║","██║   ██║","██║   ██║","╚██████╔╝"," ╚═════╝ "],
" ":["   ","   ","   ","   ","   ","   "],
}
def _pad_sh():
    for ch, rows in _SH.items():
        w = max(len(r) for r in rows)
        _SH[ch] = [r.ljust(w) for r in rows]
_pad_sh()
def _glyph(ch): return _SH.get(ch.upper(), _SH[" "])
def _render_line(text):
    rows = ["", "", "", "", "", ""]
    for ch in text:
        g = _glyph(ch)
        for r in range(6):
            rows[r] += g[r]
    return rows
def _wrap(text, maxw):
    lines, cur = [], ""
    for w in text.split(" "):
        test = (cur+" "+w).strip()
        width = sum(len(_glyph(ch)[0]) for ch in test)
        if width <= maxw or not cur: cur = test
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines
def ascii_banner(text, color):
    try: cols = os.get_terminal_size().columns
    except Exception: cols = 90
    out = []
    for line in _wrap(text.upper(), max(20, cols-1)):
        for row in _render_line(line):
            out.append(color+row+RESET)
        out.append("")
    return "\n".join(out).rstrip("\n")

def header():
    print(CLEAR, end="")
    print(ascii_banner("RIGHT HAND OF THE SUN", CYAN))
    print(ascii_banner("FLAREON", WHITE + BOLD))
    print(c("  SECURE NODE  .  ACCESS LOCKED  .  NO EXIT", CYANdd))
    print(c("  " + "-" * 44, CYANdd))
    print()

# ---- boot ----
def boot():
    header()
    v = load_vault()
    slow("> initializing SOLARIS secure node ...", CYANdd)
    slow("> mounting vault partition ............ OK", CYANdd)
    slow("> integrity check ..................... OK", CYANdd)
    print()
    print(c("  \u25B8 Vault sealed. Authenticate to open it.", CYANd))
    print(c("  \u25B8 3 wrong attempts = SELF-DESTRUCT.", AMBER))
    print(c("  \u25B8 Type 'Destroy' to purge it manually.", CYANd))
    print()
    att = v.get("attempts", 0)
    if att > 0:
        print(c("  ! %d failed attempt(s) on record. %d remaining."
                % (att, MAX_ATTEMPTS - att), RED))
        print()

# ---- self destruct ----
def self_destruct(reason):
    v = load_vault()
    files = v.get("files", [])
    nuke_vault_file()  # deletes ONLY the vault's data file

    print()
    slow(">> " + reason, RED, 0.01)
    slow(">> PURGE PROTOCOL ENGAGED", RED, 0.015)
    print()
    time.sleep(0.2)
    if not files:
        slow("   no files found. wiping residual sectors ...", RED, 0.008)
    else:
        for f in files:
            slow("   shredding  %s ........ DESTROYED" % f.get("name", "?"), RED, 0.006)
    slow("   overwriting index ........... DESTROYED", RED, 0.008)
    slow("   collapsing lattice .......... DESTROYED", RED, 0.008)
    print()
    time.sleep(0.3)
    big = [
        "    _    _    _      _____ ___ _     _____ ____",
        "   / \\  | |  | |    |  ___|_ _| |   | ____/ ___|",
        "  / _ \\ | |  | |    | |_   | || |   |  _| \\___ \\",
        " / ___ \\| |__| |___ |  _|  | || |___| |___ ___) |",
        "/_/   \\_\\_____|_____||_|   |___|_____|_____|____/",
        "",
        "            D E S T R O Y E D",
    ]
    for line in big:
        print(c(line, RED + BOLD))
        time.sleep(0.06)
    print()
    slow("   the vault is gone. nothing remains.", RED, 0.012)
    print(RESET)
    sys.exit(0)

# ---- vault view ----
KIND_TAG = {"phrase": "PHRASE", "code": "CODE  ", "file": "FILE  "}

def render_vault():
    v = load_vault()
    files = v.get("files", [])
    print()
    print(c("\u2588 VAULT UNSEALED  -  %d entry(ies)" % len(files), CYAN + BOLD))
    print()
    if not files:
        print(c("  (empty)", CYANdd))
    else:
        for i, f in enumerate(files, 1):
            body = f.get("body", "")
            tag = KIND_TAG.get(f.get("kind", "phrase"), "      ")
            print("  " + c("[%d] " % i, CYAN) + c(tag, AMBER) + " "
                  + f.get("name", "?")
                  + c("  . %d bytes" % len(body), CYANdd))
    print()
    print(c("  add name | text", CYANdd) + c("      (quick one-line phrase)", CYANdd))
    print(c("  note name", CYANdd) + c("            (multi-line phrase)", CYANdd))
    print(c("  code name", CYANdd) + c("            (multi-line code block)", CYANdd))
    print(c("  import path", CYANdd) + c("          (copy a real file in - original stays)", CYANdd))
    print(c("  move path", CYANdd) + c("            (move a real file in - original deleted)", CYANdd))
    print(c("  open N . export N path . rm N . ls . lock . ", CYANdd) + c("Destroy", RED))
    print(c("  terminal windows|linux . cd path . + any real command (git, pip, python...)", CYANdd))
    print()

def read_block(label):
    print(c("  %s. type your lines, finish with a line containing only  EOF" % label, CYANdd))
    lines = []
    while True:
        try:
            ln = input(c("  | ", CYANdd))
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if ln.strip() == "EOF":
            break
        lines.append(ln)
    return "\n".join(lines)

def add_entry(name, body, kind):
    v = load_vault()
    v.setdefault("files", []).append({"name": name, "body": body, "kind": kind})
    save_vault(v)
    print(c("  stored  [%s]  \"%s\"  (%d bytes)." % (kind, name, len(body)), CYAN))

def store_and_verify(name, body, kind):
    """Store an entry and confirm it is actually on disk before returning True."""
    v = load_vault()
    v.setdefault("files", []).append({"name": name, "body": body, "kind": kind})
    save_vault(v)
    check = load_vault().get("files", [])
    if check and check[-1].get("name") == name and len(check[-1].get("body", "")) == len(body):
        return True
    return False

def _current_user():
    try:
        return os.getlogin()
    except Exception:
        return getpass.getuser()

def run_shell(command, mode):
    """Run a real command in the system shell, matching the chosen terminal mode."""
    if mode == "linux":
        argv = ["bash", "-lc", command]
    elif mode == "windows":
        argv = ["cmd", "/c", command]
    else:  # flareon / native
        argv = ["cmd", "/c", command] if os.name == "nt" else ["bash", "-lc", command]
    try:
        subprocess.run(argv, cwd=os.getcwd())
    except FileNotFoundError:
        if mode == "linux":
            print(c("  linux shell (bash) not found on this system.", AMBER))
            print(c("  install Git Bash or WSL, or switch with: terminal windows", CYANdd))
        else:
            print(c("  shell not available.", AMBER))
    except KeyboardInterrupt:
        print()
    except Exception as e:
        print(c("  error: %s" % e, RED))

def run_program(name, mode):
    """Jump to PROGRAMS_DIR and run the given program (e.g. 'run 4' -> 4.py / 4.exe)."""
    target = PROGRAMS_DIR
    if not os.path.isdir(target):
        print(c("  programs folder not found: %s" % target, AMBER))
        print(c("  create it, or move your programs there.", CYANdd))
        return
    os.chdir(target)
    files = []
    try:
        files = [f for f in sorted(os.listdir(target)) if os.path.isfile(os.path.join(target, f))]
    except Exception:
        pass
    if not name:
        print(c("  in %s" % target, CYANd))
        if files:
            print(c("  programs: " + ", ".join(files), CYANdd))
        print(c("  usage: run <program>", CYANdd))
        return
    candidates = [name, name + ".py", name + ".pyw", name + ".exe",
                  name + ".bat", name + ".cmd", name + ".sh"]
    found = None
    for cand in candidates:
        if os.path.isfile(os.path.join(target, cand)):
            found = cand
            break
    if not found:
        print(c("  no program '%s' in %s" % (name, target), AMBER))
        if files:
            print(c("  available: " + ", ".join(files), CYANdd))
        return
    print(c("  running %s  (in %s)" % (found, target), CYAN))
    ext = os.path.splitext(found)[1].lower()
    if ext in (".py", ".pyw"):
        py = "python" if os.name == "nt" else "python3"
        run_shell('%s "%s"' % (py, found), mode)
    elif ext == ".sh":
        run_shell('bash "%s"' % found, "linux")
    else:
        run_shell('"%s"' % found, mode)

def build_prompt(mode):
    """The prompt never changes with the terminal mode; mode only picks the shell.
    'vault' stays cyan, the '$' is dark blue."""
    return c("vault", CYAN + BOLD) + c("$ ", BLUE + BOLD)

# ---- open session ----
def vault_session():
    mode = load_vault().get("mode", "flareon")
    while True:
        try:
            raw = input(build_prompt(mode))
        except (EOFError, KeyboardInterrupt):
            print()
            print(c("  (type 'lock' to seal or 'Destroy' to purge)", CYANdd))
            continue
        cmd = raw.strip()
        low = cmd.lower()

        if is_destroy(cmd):
            self_destruct("MANUAL DESTRUCT COMMAND ACCEPTED")

        elif low == "ls":
            render_vault()

        elif low == "help":
            print(c("  VAULT  :  add name | text . note name . code name", CYANdd))
            print(c("            import path (copy) . move path (cut) . export N path", CYANdd))
            print(c("            open N . rm N . ls . lock . Destroy", CYANdd))
            print(c("  SHELL  :  cd path . cls . terminal windows | linux | flareon", CYANdd))
            print(c("  RUN    :  run <program>   (jumps to Documents\\1 and launches it)", CYANdd))
            print(c("            anything else runs in the REAL terminal:", CYANdd))
            print(c("            git clone <url> . pip install x . python x.py . dir . ls ...", CYANdd))

        elif low == "clear":
            header()

        elif low == "lock":
            print(c("  VAULT RE-SEALED.", AMBER))
            return

        elif low.startswith("note"):
            name = cmd[4:].strip()
            if not name:
                print(c("  usage: note <name>", AMBER)); continue
            body = read_block("phrase/note")
            add_entry(name, body, "phrase")

        elif low.startswith("code"):
            name = cmd[4:].strip()
            if not name:
                print(c("  usage: code <name>", AMBER)); continue
            body = read_block("code")
            add_entry(name, body, "code")

        elif low.startswith("import"):
            arg = cmd[6:].strip()
            if not arg:
                print(c("  usage: import <path to file>", AMBER)); continue
            found = resolve_path(arg)
            if not found:
                print(c("  file not found: %s" % arg, AMBER))
                print(c("  looked in current folder: %s" % os.getcwd(), CYANdd))
                print(c("  and script folder:        %s" % BASE, CYANdd))
                print(c("  tip: use the full path, e.g.  import C:\\Users\\You\\Desktop\\file.py", CYANdd))
                print(c("  tip: to type code by hand instead, use:  code <name>", CYANdd))
                continue
            try:
                with open(found, "r", encoding="utf-8", errors="replace") as fh:
                    body = fh.read()
            except Exception as e:
                print(c("  could not read: %s" % e, RED)); continue
            add_entry(os.path.basename(found), body, "file")

        elif low.split(" ", 1)[0] in ("move", "mv"):
            parts = cmd.split(" ", 1)
            arg = parts[1].strip().strip('"').strip("'") if len(parts) > 1 else ""
            if not arg:
                print(c("  usage: move <path to file>", AMBER)); continue
            found = resolve_path(arg)
            if not found:
                print(c("  file not found: %s" % arg, AMBER))
                print(c("  looked in current folder: %s" % os.getcwd(), CYANdd))
                continue
            base = os.path.basename(found)
            print(c("  MOVE stores \"%s\" in the vault and DELETES the original from disk." % base, AMBER))
            print(c("  (it will then only exist inside the vault, and dies if the vault self-destructs)", CYANdd))
            try:
                ans = input(c("  continue? (y/N) ", CYAN + BOLD)).strip().lower()
            except (EOFError, KeyboardInterrupt):
                ans = "n"; print()
            if ans not in ("y", "yes"):
                print(c("  cancelled. original left untouched.", CYANd)); continue
            try:
                with open(found, "r", encoding="utf-8", errors="replace") as fh:
                    body = fh.read()
            except Exception as e:
                print(c("  could not read: %s" % e, RED)); continue
            if not store_and_verify(base, body, "file"):
                print(c("  vault did not confirm the save. original NOT deleted.", RED)); continue
            try:
                os.remove(found)
                print(c("  moved  \"%s\"  into the vault. original removed from disk." % base, CYAN))
            except Exception as e:
                print(c("  stored, but could not delete original: %s" % e, RED))

        elif low.startswith("add"):
            rest = cmd[3:].strip()
            if "|" in rest:
                name, body = rest.split("|", 1)
                name, body = name.strip(), body.strip()
                if not name:
                    print(c("  usage: add <name> | <text>", AMBER)); continue
                add_entry(name, body, "phrase")
            elif rest:
                body = read_block("phrase/note")
                add_entry(rest, body, "phrase")
            else:
                print(c("  usage: add <name> | <text>   (or  add <name>  for multi-line)", AMBER))

        elif low.startswith("export"):
            rest = cmd[6:].strip()
            parts = rest.split(None, 1)
            v = load_vault(); files = v.get("files", [])
            if len(parts) < 2 or not parts[0].isdigit():
                print(c("  usage: export <N> <path>", AMBER)); continue
            n = int(parts[0]); outpath = parts[1].strip().strip('"').strip("'")
            outpath = os.path.expanduser(outpath)
            if not (1 <= n <= len(files)):
                print(c("  no such entry.", AMBER)); continue
            try:
                with open(outpath, "w", encoding="utf-8") as fh:
                    fh.write(files[n - 1].get("body", ""))
                print(c("  exported  \"%s\"  ->  %s" % (files[n-1].get("name","?"), outpath), CYAN))
            except Exception as e:
                print(c("  could not write: %s" % e, RED))

        elif low.startswith("open"):
            digits = "".join(ch for ch in cmd if ch.isdigit())
            v = load_vault(); files = v.get("files", [])
            n = int(digits) if digits else 0
            if 1 <= n <= len(files):
                f = files[n - 1]
                print()
                print(c("  \u2588 " + f.get("name", "?") + "   ["
                        + f.get("kind", "phrase") + "]", CYAN + BOLD))
                print(c("  " + "-" * 44, CYANdd))
                body = f.get("body") or "(empty)"
                for ln in body.split("\n"):
                    print("  " + ln)
                print(c("  " + "-" * 44, CYANdd))
                print()
            else:
                print(c("  no such entry.", AMBER))

        elif low.split()[:1] == ["rm"] and len(cmd.split()) == 2 and cmd.split()[1].isdigit():
            n = int(cmd.split()[1])
            v = load_vault(); files = v.get("files", [])
            if 1 <= n <= len(files):
                removed = files.pop(n - 1)
                save_vault(v)
                print(c("  deleted vault entry  \"%s\"." % removed.get("name", "?"), AMBER))
            else:
                print(c("  no such entry.", AMBER))

        elif low.split(" ", 1)[0] == "terminal":
            parts = cmd.split(" ", 1)
            choice = parts[1].strip().lower() if len(parts) > 1 else ""
            if choice in ("windows", "win", "cmd"):
                mode = "windows"
            elif choice in ("linux", "bash", "unix"):
                mode = "linux"
            elif choice in ("flareon", "default", "neon"):
                mode = "flareon"
            else:
                print(c("  current terminal: %s" % mode, CYAN))
                print(c("  choose:  terminal windows  .  terminal linux  .  terminal flareon", CYANdd))
                continue
            v = load_vault(); v["mode"] = mode; save_vault(v)
            print(c("  terminal style set to: %s" % mode, CYAN))

        elif low == "cls":
            header()

        elif low == "cd" or low.startswith("cd "):
            target = cmd[2:].strip()
            if not target:
                print(c("  " + os.getcwd(), CYANd))
            else:
                dest = resolve_dir(target)
                if dest is None:
                    print(c("  the system cannot find the path: %s" % target, AMBER))
                    print(c("  shortcuts: user . desktop . documents . downloads . pictures", CYANdd))
                else:
                    try:
                        os.chdir(dest)
                    except Exception:
                        print(c("  cannot enter: %s" % dest, AMBER))

        elif low.split()[:1] == ["run"]:
            parts = cmd.split(None, 1)
            prog = parts[1].strip().strip('"').strip("'") if len(parts) > 1 else ""
            run_program(prog, mode)

        elif cmd == "":
            continue
        else:
            # not a vault command -> run it in the real terminal (git, pip, python, dir, ls, ...)
            run_shell(cmd, mode)

# ---- password screen ----
def lock_screen():
    while True:
        v = load_vault()
        att = v.get("attempts", 0)
        try:
            pw = getpass.getpass(c("PASSWORD: ", CYAN + BOLD))
        except (EOFError, KeyboardInterrupt):
            print()
            print(c("  there is no exit from this vault. authenticate or type 'Destroy'.", CYANd))
            continue

        if is_destroy(pw):
            self_destruct("MANUAL DESTRUCT COMMAND ACCEPTED")
        elif is_unlock(pw):
            v["attempts"] = 0
            save_vault(v)
            print()
            print(c("AUTHENTICATION ACCEPTED.", CYAN + BOLD))
            render_vault()
            vault_session()  # on return (lock), show the screen again
            header()
        else:
            att += 1
            v["attempts"] = att
            save_vault(v)
            left = MAX_ATTEMPTS - att
            if left <= 0:
                print(c("ACCESS DENIED.", RED + BOLD))
                self_destruct("INTRUSION DETECTED - BREACH LIMIT REACHED")
            else:
                print(c("ACCESS DENIED. %d attempt(s) left before purge." % left, RED))

def main():
    _enable_ansi_windows()
    check_integrity()
    try:
        boot()
        lock_screen()
    finally:
        sys.stdout.write(RESET)

if __name__ == "__main__":
    main()
