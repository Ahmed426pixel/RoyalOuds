"""The one-time code that protects the first admin set-up (kept in data/setup-code.txt)."""
import os, secrets
import config

PATH = os.path.join(config.DATA_DIR, "setup-code.txt")


def new_code():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    code = f"{secrets.randbelow(900000) + 100000}"
    with open(PATH, "w") as f:
        f.write(code + "\n")
    return code
