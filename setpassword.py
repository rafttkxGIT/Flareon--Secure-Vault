#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Change the Flareon vault ACCESS password without ever writing it in plain text.
Run:  python set_password.py
It hashes the new password and patches flareon_vault.py in place.
"""
import os, re, hashlib, binascii, getpass

BASE = os.path.dirname(os.path.abspath(__file__))
VAULT = os.path.join(BASE, "flareon_vault.py")

def main():
    try:
        src = open(VAULT, encoding="utf-8").read()
    except Exception as e:
        print("could not open flareon_vault.py:", e); return

    m_salt = re.search(r'_SALT\s*=\s*"([0-9a-fA-F]+)"', src)
    m_iter = re.search(r'_ITER\s*=\s*(\d+)', src)
    if not (m_salt and m_iter):
        print("could not find _SALT / _ITER in flareon_vault.py"); return
    salt = binascii.unhexlify(m_salt.group(1))
    iters = int(m_iter.group(1))

    pw1 = getpass.getpass("new access password: ")
    pw2 = getpass.getpass("confirm password:    ")
    if not pw1:
        print("empty password, aborted."); return
    if pw1 != pw2:
        print("passwords do not match, aborted."); return
    if len(pw1) < 6:
        print("note: short passwords are easy to brute-force. 8+ chars recommended.")

    newhash = binascii.hexlify(
        hashlib.pbkdf2_hmac("sha256", pw1.encode("utf-8"), salt, iters)).decode()

    new_src, n = re.subn(r'(_UNLOCK_HASH\s*=\s*")[0-9a-fA-F]+(")',
                         r'\g<1>' + newhash + r'\g<2>', src)
    if n != 1:
        print("could not patch _UNLOCK_HASH."); return
    open(VAULT, "w", encoding="utf-8").write(new_src)
    print("done. access password updated (stored only as a hash).")

if __name__ == "__main__":
    main()
