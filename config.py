"""Server settings. Everything a shop owner changes (names, prices, text, WhatsApp, e-mail, payments, SEO) is in the
admin panel at /admin, not here. These say where the data is kept, and hold the admin login.

Online on Vercel, two settings come from the project's connected stores and need nothing from you:
  DATABASE_URL              the Neon Postgres database (set when you connect Neon); without it, data/royalouds.db
  BLOB_READ_WRITE_TOKEN     the Vercel Blob store for uploaded pictures (set when you connect Blob)

Optional environment variables (they win over the values below):
  ROYALOUDS_DATA            folder for the database and the secret key (default: the data folder next to this file)
  ROYALOUDS_SECRET          secret used to sign cookies (default: made once and kept in data/secret.key)
  ROYALOUDS_ADMIN_USER      admin username
  ROYALOUDS_ADMIN_HASH      admin password hash (make one with: python set_admin_password.py)
  ROYALOUDS_SECURE_COOKIES  0 only for testing on plain http; live sites run on https and keep the default
"""
import os, secrets

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("ROYALOUDS_DATA", os.path.join(HERE, "data"))
DB_PATH = os.environ.get("ROYALOUDS_DB", os.path.join(DATA_DIR, "royalouds.db"))
if not os.environ.get("ROYALOUDS_DB") and not os.path.exists(DB_PATH) and os.path.exists(os.path.join(DATA_DIR, "zarin.db")):
    DB_PATH = os.path.join(DATA_DIR, "zarin.db")     # the database from before the name change keeps working

# Online: the Postgres database (Neon on Vercel sets DATABASE_URL; some setups call it POSTGRES_URL)
DATABASE_URL = (os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or "").strip()
DB_TARGET = DATABASE_URL or DB_PATH
ONLINE_READ_ONLY = bool(os.environ.get("VERCEL"))      # Vercel: the site's own folder cannot be written to

# Login cookies are only sent over https unless this is switched off (python app.py switches it off for local testing).
SECURE_COOKIES = os.environ.get("ROYALOUDS_SECURE_COOKIES", "1") != "0"

# ---------------------------------------------------------------- the admin login (fixed)
# Only the password's hash is kept here, never the password itself. To change the password, run
#     python set_admin_password.py
# and it rewrites the line below.
ADMIN_USER = os.environ.get("ROYALOUDS_ADMIN_USER", "royaloudsadmin")
ADMIN_HASH = os.environ.get("ROYALOUDS_ADMIN_HASH", "pbkdf2:sha256:600000$1e336DOhA5RGrOHv$84c4686735b47b35c89a483453f2d1901437cf3b8820dfe69e83f39a3d5e75b7")


def secret_key():
    if os.environ.get("ROYALOUDS_SECRET"):
        return os.environ["ROYALOUDS_SECRET"]
    os.makedirs(DATA_DIR, exist_ok=True)
    path = os.path.join(DATA_DIR, "secret.key")
    if not os.path.exists(path):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)   # readable by the site only
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()
