#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Seal the Flareon vault: lock flareon_vault.py so that ANY later edit makes it
self-destruct on the next run. Run this once, after everything is set up:
    python seal_vault.py
Run it again any time you intentionally change the vault, to re-seal.
"""
import os, hashlib

BASE = os.path.dirname(os.path.abspath(__file__))
VAULT = os.path.join(BASE, "flareon_vault.py")

def self_hash(src):
    out = []
    for ln in src.split("\n"):
        out.append('_SELF_HASH = "UNSEALED"' if ln.startswith("_SELF_HASH") else ln)
    return hashlib.sha256("\n".join(out).encode("utf-8")).hexdigest()

def main():
    try:
        src = open(VAULT, encoding="utf-8").read()
    except Exception as e:
        print("could not open flareon_vault.py:", e); return
    if "_SELF_HASH" not in src:
        print("no _SELF_HASH marker found in flareon_vault.py"); return
    h = self_hash(src)
    out = []
    done = False
    for ln in src.split("\n"):
        if ln.startswith("_SELF_HASH") and not done:
            out.append('_SELF_HASH = "%s"' % h); done = True
        else:
            out.append(ln)
    open(VAULT, "w", encoding="utf-8").write("\n".join(out))
    print("sealed. the vault will now self-destruct if flareon_vault.py is edited.")
    print("re-run this after any intentional change to re-seal.")

if __name__ == "__main__":
    main()
