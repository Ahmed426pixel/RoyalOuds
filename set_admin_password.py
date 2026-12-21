"""Change the admin password (or username):  python set_admin_password.py
It asks for the new password twice, then saves only its hash in config.py. Restart / reload the site afterwards;
every device that was logged in is logged out."""
import getpass, os, re, sys
from werkzeug.security import generate_password_hash

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "config.py")


def main():
    user = input("Admin username (Enter keeps the current one): ").strip()
    if user and not re.fullmatch(r"[A-Za-z0-9_.@-]{3,40}", user):
        sys.exit("Use 3 to 40 letters, numbers or . _ @ -")
    pw = getpass.getpass("New password (at least 12 characters): ")
    if len(pw) < 12:
        sys.exit("Too short: use at least 12 characters.")
    if pw != getpass.getpass("Type it again: "):
        sys.exit("The two passwords are not the same.")
    h = generate_password_hash(pw, method="pbkdf2:sha256:600000")
    src = open(CONFIG, encoding="utf-8").read()
    src = re.sub(r'ADMIN_HASH = os\.environ\.get\("ROYALOUDS_ADMIN_HASH", "[^"]*"\)',
                 f'ADMIN_HASH = os.environ.get("ROYALOUDS_ADMIN_HASH", "{h}")', src)
    if user:
        src = re.sub(r'ADMIN_USER = os\.environ\.get\("ROYALOUDS_ADMIN_USER", "[^"]*"\)',
                     f'ADMIN_USER = os.environ.get("ROYALOUDS_ADMIN_USER", "{user}")', src)
    open(CONFIG, "w", encoding="utf-8").write(src)
    print("Saved in config.py. Reload the website (on PythonAnywhere: the Reload button on the Web tab).")


if __name__ == "__main__":
    main()
