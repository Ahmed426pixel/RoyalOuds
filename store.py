"""The shop's data: settings, editable text, products and their sizes, orders and viewing requests.

On your computer everything lives in one SQLite file (data/royalouds.db). Online (Vercel) it lives in a Postgres
database (Neon), found through the DATABASE_URL setting; the same SQL runs on both (see PgConnection below).
The first time the site starts it creates the tables and fills them from catalog.py, so the site looks exactly as
before until you change things in the admin.
"""
import functools, hashlib, json, os, re, secrets, sqlite3, time
from contextlib import contextmanager

import catalog, texts

HERE = os.path.dirname(os.path.abspath(__file__))
# Pictures, scripts and film frames: public/static/ (served by Vercel's CDN), or static/ in an older checkout.
STATIC = os.path.join(HERE, "public", "static") if os.path.isdir(os.path.join(HERE, "public", "static")) \
    else os.path.join(HERE, "static")

UNITS = ["mg", "g", "ml", "tola", "kg", "l"]

ORDER_STATUSES = [
    ("new", "New"),
    ("confirmed", "Confirmed"),
    ("shipped", "Sent"),
    ("delivered", "Delivered"),
    ("cancelled", "Cancelled"),
]
PAYMENT_STATUSES = [
    ("unpaid", "To collect on delivery"),
    ("awaiting", "Awaiting payment"),
    ("paid", "Paid"),
    ("failed", "Payment failed"),
    ("refunded", "Refunded"),
]
METHODS = {"cod": "Cash on delivery", "bank": "Bank transfer"}

SETTING_DEFAULTS = {
    # store
    "brand": "RoyaleOuds",
    "tagline": "Pure water-distilled ouds",
    "currency": "Rs",
    "whatsapp": "923279619800",
    "email": "orders@royaleouds.example",
    "phone": "",
    "address": "Viewings by appointment only",
    "site_url": "",
    "order_prefix": "RO",
    # delivery
    "delivery_fee": "0",
    "free_over": "0",
    "courier_name": "Daewoo Fastex",
    "courier_logo": "",
    # the two ways to pay: cash on delivery and bank transfer (the customer sends the screenshot on WhatsApp)
    "pay_cod": "1",
    "pay_bank": "1",
    "cod_max": "0",
    # search engines and social media
    "seo_title": "",
    "seo_keywords": ("oud, oud oil, oud attar, attar, attar in Pakistan, buy oud online in Pakistan, oud price in Pakistan, "
                     "original oud, pure oud oil, agarwood oil, oud perfume, oud for men, oud for women, attar for men, "
                     "luxury attar, perfume oil, Oud Kinam, Kinam oud, Oud Cambodi, Cambodian oud, Silani Oud, Ceylon Oud, "
                     "Indian Sandalwood, sandalwood oil, sandalwood attar, chandan attar, Sri Lankan oud, 3 ml oud, water distilled oud, pure oud without chemicals, French Jasmine attar, jasmine attar, Iranian Zafran, saffron attar, "
                     "zafran attar, best oud in Pakistan, oud Lahore, oud Karachi, oud Islamabad, oud gift, RoyaleOuds, Royale Ouds, royal oud attar"),
    "google_verification": "",
    "bing_verification": "",
    "instagram": "",
    "facebook": "",
    "tiktok": "",
    "youtube": "",
    # bank transfer
    "bank_name": "MCB Bank",
    "bank_title": "MUHAMMAD MANZAR MAQBOOL",
    "bank_account": "1627866411002353",
    "bank_iban": "PK87MUCB1627866411002353",
    # email notifications
    "notify_email": "",
    "smtp_host": "",
    "smtp_port": "587",
    "smtp_user": "",
    "smtp_password": "",
    "smtp_from": "",
    "smtp_ssl": "0",
    "email_customers": "1",
    # admin
}


def now():
    return time.time()


# ---------------------------------------------------------------- connection

def is_postgres(target):
    return str(target or "").startswith(("postgres://", "postgresql://"))


def connect(target):
    """A database connection: Postgres when target is a postgres:// address, otherwise the SQLite file at target."""
    if is_postgres(target):
        return PgConnection(target)
    con = sqlite3.connect(target, timeout=15, isolation_level=None)   # autocommit; transactions are explicit
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    return con


@contextmanager
def tx(con):
    """One write transaction, one at a time. On SQLite, BEGIN IMMEDIATE takes the write lock at once; on Postgres a
    transaction lock does the same. So two orders for the last bottle can never both succeed."""
    if isinstance(con, PgConnection):
        con.execute("BEGIN")
        con.execute("SELECT pg_advisory_xact_lock(784512)")
    else:
        con.execute("BEGIN IMMEDIATE")
    try:
        yield con
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise


# ---------------------------------------------------------------- Postgres (the live site on Vercel + Neon)

PG_KEYS = {"settings": "key", "redirects": "old_slug"}                # tables written with INSERT OR REPLACE
PG_ID_TABLES = ("products", "variants", "orders", "order_items", "enquiries")   # tables whose new row id is read


class Row(dict):
    """A result row read like SQLite's: row["name"], row[0] and dict(row) all work."""
    __slots__ = ("_vals",)

    def __getitem__(self, k):
        return self._vals[k] if isinstance(k, (int, slice)) else dict.__getitem__(self, k)

    def __iter__(self):                                         # like SQLite: tuple(row) gives the values
        return iter(self._vals)

    def __len__(self):
        return len(self._vals)


def _pg_rows(cursor):
    names = [c.name for c in cursor.description or []]

    def make(values):
        r = Row(zip(names, values))
        r._vals = values
        return r
    return make


@functools.lru_cache(maxsize=512)
def pg_sql(sql):
    """The site's SQLite SQL, written for Postgres. Returns (sql, reads_new_id) or None for SQLite-only commands."""
    q = sql.strip().rstrip(";")
    m = re.match(r"(?is)^PRAGMA\s+table_info\((\w+)\)$", q)
    if m:
        return (f"SELECT column_name AS name FROM information_schema.columns "
                f"WHERE table_schema = current_schema() AND table_name = '{m.group(1)}'", False)
    if re.match(r"(?i)^PRAGMA\b", q):
        return None
    if re.match(r"(?i)^BEGIN\b", q):
        return ("BEGIN", False)
    if re.match(r"(?i)^(CREATE|ALTER)\b", q):                  # column types: SQLite's REAL is a full double
        q = re.sub(r"(?i)\bINTEGER PRIMARY KEY\b", "SERIAL PRIMARY KEY", q)
        q = re.sub(r"(?i)\bREAL\b", "DOUBLE PRECISION", q)
    q = re.sub(r"(?i)\s+LIKE\s+", " ILIKE ", q)
    new_id = False
    m = re.match(r"(?is)^INSERT\s+OR\s+REPLACE\s+INTO\s+(\w+)\s*\(([^)]*)\)(.*)$", q)
    if m:
        table, cols, rest = m.group(1), [c.strip() for c in m.group(2).split(",")], m.group(3)
        key = PG_KEYS[table]
        upd = ", ".join(f"{c}=EXCLUDED.{c}" for c in cols if c != key)
        q = f"INSERT INTO {table}({', '.join(cols)}){rest} ON CONFLICT ({key}) DO " + (f"UPDATE SET {upd}" if upd else "NOTHING")
    elif re.match(r"(?is)^INSERT\s+OR\s+IGNORE\s+INTO\b", q):
        q = re.sub(r"(?is)^INSERT\s+OR\s+IGNORE\s+INTO\b", "INSERT INTO", q) + " ON CONFLICT DO NOTHING"
    else:
        m = re.match(r"(?is)^INSERT\s+INTO\s+(\w+)\b", q)
        if m and m.group(1) in PG_ID_TABLES and not re.search(r"(?i)\bON\s+CONFLICT\b|\bRETURNING\b", q):
            q += " RETURNING id"
            new_id = True
    return (q.replace("%", "%%").replace("?", "%s"), new_id)


class PgCursor:
    def __init__(self, cur, new_id):
        self._cur = cur
        self.lastrowid = cur.fetchone()[0] if new_id else None
        self.rowcount = cur.rowcount

    def fetchone(self):
        return self._cur.fetchone() if self._cur.description else None

    def fetchall(self):
        return self._cur.fetchall() if self._cur.description else []

    def __iter__(self):
        return iter(self.fetchall())


class _NoRows:
    lastrowid, rowcount = None, 0

    def fetchone(self):
        return None

    def fetchall(self):
        return []

    def __iter__(self):
        return iter(())


class PgConnection:
    """A Postgres connection that takes the same calls (and the same SQL) as the SQLite one."""

    def __init__(self, url):
        import psycopg                                          # only needed online
        self._con = psycopg.connect(url, autocommit=True, row_factory=_pg_rows, prepare_threshold=None,
                                    connect_timeout=10)

    def execute(self, sql, params=()):
        t = pg_sql(sql)
        if t is None:
            return _NoRows()
        q, new_id = t
        params = tuple(int(p) if isinstance(p, bool) else p for p in (params or ()))
        cur = self._con.cursor()
        cur.execute(q, params)
        return PgCursor(cur, new_id)

    def executescript(self, script):
        for part in script.split(";"):
            if part.strip():
                self.execute(part)

    def close(self):
        self._con.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS products(
    id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL, n1 TEXT NOT NULL, n2 TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT '', line TEXT NOT NULL DEFAULT '', story TEXT NOT NULL DEFAULT '',
    top TEXT NOT NULL DEFAULT '', heart TEXT NOT NULL DEFAULT '', base TEXT NOT NULL DEFAULT '',
    oil TEXT NOT NULL DEFAULT '#e9a659', upright INTEGER NOT NULL DEFAULT 0, edition TEXT NOT NULL DEFAULT '',
    chapters TEXT NOT NULL DEFAULT '[]', img_card TEXT NOT NULL DEFAULT '', img_card_sm TEXT NOT NULL DEFAULT '',
    img_wide TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1,
    seo_title TEXT NOT NULL DEFAULT '', seo_description TEXT NOT NULL DEFAULT '', film_dir TEXT NOT NULL DEFAULT '',
    created REAL, updated REAL);
CREATE TABLE IF NOT EXISTS redirects(old_slug TEXT PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS variants(
    id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    amount REAL NOT NULL, unit TEXT NOT NULL DEFAULT 'mg', price INTEGER NOT NULL, compare_at INTEGER,
    stock INTEGER, position INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, price_usd INTEGER);
CREATE TABLE IF NOT EXISTS orders(
    id INTEGER PRIMARY KEY, number TEXT UNIQUE NOT NULL, token TEXT NOT NULL, created REAL, updated REAL,
    status TEXT NOT NULL, method TEXT NOT NULL, payment TEXT NOT NULL,
    name TEXT, phone TEXT, email TEXT, city TEXT, address TEXT, notes TEXT,
    subtotal INTEGER NOT NULL, delivery INTEGER NOT NULL, total INTEGER NOT NULL, currency TEXT,
    paid_at REAL, admin_note TEXT NOT NULL DEFAULT '', restocked INTEGER NOT NULL DEFAULT 0, ip TEXT);
CREATE TABLE IF NOT EXISTS order_items(
    id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER, variant_id INTEGER, name TEXT, size TEXT, price INTEGER, qty INTEGER, line_total INTEGER);
CREATE TABLE IF NOT EXISTS enquiries(
    id INTEGER PRIMARY KEY, created REAL, name TEXT, phone TEXT, email TEXT, attar TEXT, message TEXT, ip TEXT,
    handled INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS reviews(
    id INTEGER PRIMARY KEY, product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    created REAL NOT NULL, edited REAL, name TEXT NOT NULL, body TEXT NOT NULL, ip TEXT,
    status TEXT NOT NULL DEFAULT 'pending', rating INTEGER, images TEXT NOT NULL DEFAULT '[]');
CREATE INDEX IF NOT EXISTS reviews_product ON reviews(product_id, created);
CREATE INDEX IF NOT EXISTS orders_created ON orders(created);
CREATE INDEX IF NOT EXISTS variants_product ON variants(product_id);
"""


def init(con):
    if isinstance(con, PgConnection):
        with tx(con):                                   # two cold starts at once must not both create the tables
            con.executescript(SCHEMA)
    else:
        con.executescript(SCHEMA)
    cols = [r["name"] for r in con.execute("PRAGMA table_info(enquiries)")]
    if "handled" not in cols:                                   # enquiries table from an earlier version
        con.execute("ALTER TABLE enquiries ADD COLUMN handled INTEGER NOT NULL DEFAULT 0")
    cols = [r["name"] for r in con.execute("PRAGMA table_info(products)")]
    for c in ("seo_title", "seo_description", "film_dir"):      # products table from an earlier version
        if c not in cols:
            con.execute(f"ALTER TABLE products ADD COLUMN {c} TEXT NOT NULL DEFAULT ''")
    add_columns(con)
    if not con.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
        seed(con)
    if not con.execute("SELECT 1 FROM settings WHERE key='v2'").fetchone():
        upgrade(con)
    if not con.execute("SELECT 1 FROM settings WHERE key='v3'").fetchone():
        upgrade_name(con)
    if not con.execute("SELECT 1 FROM settings WHERE key='v4'").fetchone():
        upgrade_royale(con)
    if not con.execute("SELECT 1 FROM settings WHERE key='v5'").fetchone():
        upgrade_prices(con)


def add_columns(con):
    """Columns that databases from before January 2027 do not have. Reviews already there wait for approval."""
    want = [("variants", "price_usd", "INTEGER"), ("reviews", "status", "TEXT NOT NULL DEFAULT 'pending'"),
            ("reviews", "rating", "INTEGER"), ("reviews", "images", "TEXT NOT NULL DEFAULT '[]'")]
    have = {t: {r["name"] for r in con.execute(f"PRAGMA table_info({t})")} for t in ("variants", "reviews")}
    if all(c in have[t] for t, c, _ in want):
        return
    with tx(con):                                               # one copy of the site at a time
        for t, c, kind in want:
            if c not in {r["name"] for r in con.execute(f"PRAGMA table_info({t})")}:
                con.execute(f"ALTER TABLE {t} ADD COLUMN {c} {kind}")


# The wording the seven products had before, as short hashes: only text nobody has changed in the admin is replaced.
OLD_WORDS = {"french-jasmine": {"kind": "c354bea4b8", "line": "a820b0c779", "story": "1cc7868de1", "top": "8059fd3e41", "heart": "81fd812a9d", "base": "0df08af8b4", "chapters": "ccf9f7c3ae"},
             "sandal-oud": {"kind": "cb6f40f0e6", "line": "9ed3d10ff8", "story": "ce3de26c66", "top": "0508433dfd", "heart": "3ab4819b8b", "base": "c195cd0752", "chapters": "4d25ee94ac"},
             "ceylon-oud": {"kind": "be92bfdbc8", "line": "4f4ac3fb34", "story": "f6fb53f541", "top": "0b5fd9186d", "heart": "33bf4f507c", "base": "220e2795a9", "chapters": "521918a7a9"},
             "iranian-zafran": {"kind": "1b985a255c", "line": "05ba1fb8ae", "story": "295f5e58df", "top": "5acad80b97", "heart": "c3cc1d94c7", "base": "2a767a4856", "chapters": "f656a750be"},
             "silani-oud": {"kind": "222d72b331", "line": "09e76a6f96", "story": "357aa69ed7", "top": "10a3c8e262", "heart": "a7986fbeda", "base": "f3e22b88c5", "chapters": "0039c02f0b"},
             "oud-cambodi": {"kind": "a5937da3d4", "line": "16ead3abc0", "story": "24acdab5ab", "top": "f5ea817d31", "heart": "c346dbf60d", "base": "ff4c41af6c", "chapters": "efdce4ed91"},
             "oud-kinam": {"kind": "294cafca2d", "line": "fec26894bf", "story": "a76fd7328b", "top": "062f5824cf", "heart": "1e7f4e8c3e", "base": "f3e22b88c5", "chapters": "9f218af2a2"}}
OLD_CRAFT = "b4a2235492"


def _h(v):
    return hashlib.sha1((v or "").encode()).hexdigest()[:10]


def upgrade_prices(con):
    """Once (January 2027): Sandal Oud becomes Indian Sandalwood everywhere, every oil is sold as 3 ml at its new price
    in rupees and dollars, and the product wording says how the oils are made (water-distilled, nothing added)."""
    def fix(v):
        v = v or ""
        for a, b in (("Sandal Oud", "Indian Sandalwood"), ("SANDAL OUD", "INDIAN SANDALWOOD"), ("sandal oud", "Indian sandalwood"),
                     ("/attar/sandal-oud", "/attar/indian-sandalwood")):
            v = v.replace(a, b)
        return v
    with tx(con):
        for r in con.execute("SELECT key, value FROM settings").fetchall():
            if r["key"] == "craft" and _h(r["value"]) == OLD_CRAFT:
                con.execute("UPDATE settings SET value=? WHERE key='craft'", (json.dumps([dict(title=t, body=b, img=i) for t, b, i in catalog.CRAFT]),))
            elif fix(r["value"]) != (r["value"] or ""):
                con.execute("UPDATE settings SET value=? WHERE key=?", (fix(r["value"]), r["key"]))
        con.execute("UPDATE settings SET value=? WHERE key='tagline' AND value='Attar and oud, blended by hand'", (SETTING_DEFAULTS["tagline"],))
        for p in con.execute("SELECT * FROM products").fetchall():
            f = {k: fix(p[k]) for k in ("story", "line", "kind", "seo_title", "seo_description", "chapters")}
            a = catalog.by_film(p["film_dir"] or p["slug"])
            if a:
                old = OLD_WORDS[a["film"]]
                for k in ("kind", "line", "story", "top", "heart", "base"):
                    if _h(p[k]) == old[k]:
                        f[k] = a[k]
                if _h(p["chapters"]) == old["chapters"]:
                    f["chapters"] = json.dumps(a["chapters"])
                if a["film"] == "sandal-oud":
                    if p["name"] == "Sandal Oud":
                        f.update(name=a["name"], n1=a["n1"], n2=a["n2"])
                        if "sandalwood extrait" in (f["line"] + f["story"]).lower():
                            f.update(line=a["line"], story=a["story"], kind=a["kind"])
                    if p["slug"] == "sandal-oud" and not con.execute("SELECT 1 FROM products WHERE slug=?", (a["slug"],)).fetchone():
                        f["slug"] = a["slug"]
                        con.execute("INSERT OR REPLACE INTO redirects(old_slug, product_id) VALUES('sandal-oud', ?)", (p["id"],))
                    for k in ("img_card", "img_card_sm", "img_wide"):
                        if (p[k] or "").startswith("img/sandal-oud-"):
                            f[k] = p[k].replace("img/sandal-oud-", "img/indian-sandalwood-")
                vs = con.execute("SELECT id FROM variants WHERE product_id=? ORDER BY position, id", (p["id"],)).fetchall()
                amount, unit = _parse_size(a["size"])
                if vs:                                          # the first size becomes 3 ml; any others are hidden, not lost
                    con.execute("UPDATE variants SET amount=?, unit=?, price=?, price_usd=?, compare_at=NULL, active=1 WHERE id=?",
                                (amount, unit, a["price"], a["price_usd"], vs[0]["id"]))
                    for v in vs[1:]:
                        con.execute("UPDATE variants SET active=0 WHERE id=?", (v["id"],))
                else:
                    con.execute("INSERT INTO variants(product_id,amount,unit,price,price_usd,stock,position,active) VALUES(?,?,?,?,?,NULL,1,1)",
                                (p["id"], amount, unit, a["price"], a["price_usd"]))
            f["updated"] = now()
            con.execute(f"UPDATE products SET {', '.join(k + '=?' for k in f)} WHERE id=?", (*f.values(), p["id"]))
        con.execute("UPDATE order_items SET name='Indian Sandalwood' WHERE name='Sandal Oud'")
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('v5','1')")


def upgrade_royale(con):
    """Once: RoyalOuds becomes RoyaleOuds (as in the domain, royaleouds.com) in the settings, the site text, the
    policy pages and the products' own wording. Web addresses, the login and order numbers stay as they are."""
    def fix(v):
        v = v or ""
        for a, b in (("RoyalOuds", "RoyaleOuds"), ("Royal Ouds", "Royale Ouds"), ("ROYALOUDS", "ROYALEOUDS"),
                     ("ROYAL OUDS", "ROYALE OUDS"), ("royalouds.example", "royaleouds.example")):
            v = v.replace(a, b)
        return v
    with tx(con):
        for r in con.execute("SELECT key, value FROM settings").fetchall():
            if r["key"] != "site_url" and fix(r["value"]) != (r["value"] or ""):
                con.execute("UPDATE settings SET value=? WHERE key=?", (fix(r["value"]), r["key"]))
        for r in con.execute("SELECT id, story, line, seo_title, seo_description FROM products").fetchall():
            f = {k: fix(r[k]) for k in ("story", "line", "seo_title", "seo_description") if fix(r[k]) != (r[k] or "")}
            if f:
                con.execute(f"UPDATE products SET {', '.join(k + '=?' for k in f)} WHERE id=?", (*f.values(), r["id"]))
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('v4','1')")


def upgrade_name(con):
    """Once: the store's old name, Zarin, becomes RoyalOuds in the settings, the site text and the policy pages
    (the order prefix ZR becomes RO for new orders; old order numbers stay as they are)."""
    def fix(v):
        return (v or "").replace("Zarin", "RoyalOuds").replace("ZARIN", "ROYALOUDS").replace("zarin", "royalouds")
    with tx(con):
        for r in con.execute("SELECT key, value FROM settings").fetchall():
            k, v = r["key"], r["value"]
            if k == "order_prefix":
                if v == "ZR":
                    con.execute("UPDATE settings SET value='RO' WHERE key=?", (k,))
            elif k not in ("site_url",) and fix(v) != v:
                con.execute("UPDATE settings SET value=? WHERE key=?", (fix(v), k))
        for r in con.execute("SELECT id, story, line, seo_title, seo_description FROM products").fetchall():
            f = {k: fix(r[k]) for k in ("story", "line", "seo_title", "seo_description") if fix(r[k]) != (r[k] or "")}
            if f:
                con.execute(f"UPDATE products SET {', '.join(k + '=?' for k in f)} WHERE id=?", (*f.values(), r["id"]))
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('v3','1')")


def upgrade(con):
    """Brings a database from the first version of the site up to date, once: Sandool is renamed Sandal Oud,
    card payments (Safepay) and their keys are removed, cash on delivery and bank transfer are both switched on,
    and the WhatsApp number for support and payment screenshots is set."""
    with tx(con):
        for k in ("pay_card", "safepay_env", "safepay_public_key", "safepay_secret_key", "admin_user", "admin_hash"):
            con.execute("DELETE FROM settings WHERE key=?", (k,))
        for k in ("pay_cod", "pay_bank"):
            con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?, '1')", (k,))
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('whatsapp', ?)", (SETTING_DEFAULTS["whatsapp"],))
        for r in con.execute("SELECT key, value FROM settings WHERE key LIKE 'text.%' OR key LIKE 'page.%'").fetchall():
            v = r["value"].replace("Sandool", "Sandal Oud").replace("sandool", "sandal-oud")
            if v != r["value"]:
                con.execute("UPDATE settings SET value=? WHERE key=?", (v, r["key"]))
        old = con.execute("SELECT * FROM products WHERE slug='sandool'").fetchone()
        if old and not con.execute("SELECT 1 FROM products WHERE slug='sandal-oud'").fetchone():
            f = dict(slug="sandal-oud", story=old["story"].replace("Sandool", "Sandal Oud"))
            if old["name"] == "Sandool":
                f.update(name="Sandal Oud", n1="Sandal", n2="Oud")
            for k in ("img_card", "img_card_sm", "img_wide"):
                if (old[k] or "").startswith("img/sandool-"):
                    f[k] = old[k].replace("img/sandool-", "img/sandal-oud-")
            con.execute(f"UPDATE products SET {', '.join(k + '=?' for k in f)} WHERE id=?", (*f.values(), old["id"]))
            con.execute("INSERT OR IGNORE INTO redirects(old_slug, product_id) VALUES('sandool', ?)", (old["id"],))
        con.execute("UPDATE products SET film_dir=slug WHERE film_dir=''")
        con.execute("UPDATE order_items SET name='Sandal Oud' WHERE name='Sandool'")
        con.execute("DROP TABLE IF EXISTS payments")
        con.execute("DROP INDEX IF EXISTS orders_tracker")
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('v2','1')")
    try:                                                        # the card-payment column (SQLite 3.35 and later)
        if "tracker" in [r["name"] for r in con.execute("PRAGMA table_info(orders)")]:
            con.execute("ALTER TABLE orders DROP COLUMN tracker")
    except Exception:                                           # an older SQLite that cannot drop columns
        pass


def seed(con):
    """First start: copy the products and wording from catalog.py into the database."""
    with tx(con):
        if not con.execute("SELECT 1 FROM products").fetchone():
            for i, a in enumerate(catalog.ATTARS):
                amount, unit = _parse_size(a.get("size", ""))
                cur = con.execute(
                    """INSERT INTO products(slug,name,n1,n2,kind,line,story,top,heart,base,oil,upright,edition,chapters,
                       img_card,img_card_sm,img_wide,film_dir,position,active,created,updated)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?)""",
                    (a["slug"], a["name"], a["n1"], a["n2"], a["kind"], a["line"], a["story"], a["top"], a["heart"],
                     a["base"], a["oil"], int(a["upright"]), str(a.get("edition", "")), json.dumps(a["chapters"]),
                     f"img/{a['slug']}-card.webp", f"img/{a['slug']}-card-sm.webp", f"img/{a['slug']}-wide.webp",
                     a["film"], i + 1, now(), now()))
                con.execute("INSERT INTO variants(product_id,amount,unit,price,price_usd,stock,position,active) VALUES(?,?,?,?,?,NULL,1,1)",
                            (cur.lastrowid, amount, unit, int(a["price"]), a.get("price_usd")))
        sandal = con.execute("SELECT id FROM products WHERE slug='indian-sandalwood'").fetchone()
        for old in ("sandool", "sandal-oud") if sandal else ():      # links to the old names keep working
            con.execute("INSERT OR IGNORE INTO redirects(old_slug, product_id) VALUES(?, ?)", (old, sandal["id"]))
        craft = [dict(title=t, body=b, img=img) for t, b, img in catalog.CRAFT]
        con.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('craft',?)", (json.dumps(craft),))
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('seeded','1')")
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('v2','1')")
        con.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('v3','1')")


def _parse_size(s):
    m = re.match(r"\s*([\d.]+)\s*([a-zA-Z]+)", s or "")
    if not m:
        return 1.0, "mg"
    unit = m.group(2).lower()
    return float(m.group(1)), unit if unit in UNITS else "ml"


# ---------------------------------------------------------------- settings and text

def all_settings(con):
    s = dict(SETTING_DEFAULTS)
    for r in con.execute("SELECT key, value FROM settings"):
        if not r["key"].startswith("_"):                         # _secret_key and the like are never shown
            s[r["key"]] = r["value"]
    return s


def secret_key(con):
    """The key that signs logins and bags, kept in the database so every copy of the site online shares it."""
    r = con.execute("SELECT value FROM settings WHERE key='_secret_key'").fetchone()
    if r:
        return r[0]
    with tx(con):
        con.execute("INSERT OR IGNORE INTO settings(key,value) VALUES('_secret_key', ?)", (secrets.token_hex(32),))
    return con.execute("SELECT value FROM settings WHERE key='_secret_key'").fetchone()[0]


def save_settings(con, values):
    with tx(con):
        for k, v in values.items():
            con.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                        (k, "" if v is None else str(v)))


def text_overrides(s):
    """Saved wording, from the settings dict (keys 'text.<key>')."""
    return {k[5:]: v for k, v in s.items() if k.startswith("text.")}


def craft(s):
    try:
        items = json.loads(s.get("craft") or "[]")
    except ValueError:
        items = []
    return items or [dict(title=t, body=b, img=img) for t, b, img in catalog.CRAFT]


def page(s, key):
    title, body = texts.PAGES[key]
    return s.get(f"page.{key}.title") or title, s.get(f"page.{key}.body") or body


# ---------------------------------------------------------------- products

FILMS_LIST = os.path.join(HERE, "films.json")


@functools.lru_cache(maxsize=1)
def _film_list():
    """The film folders listed in films.json (written by tools/build_media.py). Online, the frames are served by the
    CDN and are not inside the site's own code, so this list says which films exist."""
    try:
        with open(FILMS_LIST, encoding="utf-8") as f:
            return frozenset(json.load(f))
    except (OSError, ValueError):
        return frozenset()


def has_film(folder):
    folder = re.sub(r"[^a-z0-9-]", "", folder or "")
    if not folder:
        return False
    here = os.path.join(STATIC, "frames", folder)
    return (os.path.exists(os.path.join(here, "d-001.jpg")) and os.path.exists(os.path.join(here, "p-001.jpg"))) \
        or folder in _film_list()


def size_label(v):
    amt = v["amount"]
    amt = int(amt) if float(amt).is_integer() else amt
    return f"{amt:,} {v['unit']}" if isinstance(amt, int) else f"{amt:g} {v['unit']}"


def _product(row, variants, no):
    p = dict(row)
    p["upright"] = bool(p["upright"])
    p["active"] = bool(p["active"])
    try:
        p["chapters"] = json.loads(p["chapters"] or "[]")
    except ValueError:
        p["chapters"] = []
    vs = []
    for v in variants:
        v = dict(v)
        v["label"] = size_label(v)
        v["sold_out"] = v["stock"] is not None and v["stock"] <= 0
        vs.append(v)
    p["all_variants"] = vs
    p["variants"] = [v for v in vs if v["active"]]
    buyable = [v for v in p["variants"] if not v["sold_out"]]
    shown = buyable or p["variants"]
    p["price"] = min((v["price"] for v in shown), default=0)
    p["price_usd"] = next((v["price_usd"] for v in shown if v["price"] == p["price"]), None)
    p["multi_price"] = len({v["price"] for v in shown}) > 1
    p["size"] = " / ".join(v["label"] for v in p["variants"]) or ""
    p["sold_out"] = not buyable
    p["film_dir"] = p.get("film_dir") or p["slug"]
    p["film"] = has_film(p["film_dir"])
    p["no"] = no
    for k in ("img_card", "img_card_sm", "img_wide"):
        p[k] = p[k] or p["img_card"] or p["img_card_sm"] or p["img_wide"]
    return p


def products(con, active_only=True):
    rows = con.execute("SELECT * FROM products ORDER BY position, id").fetchall()
    vrows = con.execute("SELECT * FROM variants ORDER BY position, id").fetchall()
    by = {}
    for v in vrows:
        by.setdefault(v["product_id"], []).append(v)
    out, no = [], 0
    for r in rows:
        if active_only and not r["active"]:
            continue
        no += 1
        out.append(_product(r, by.get(r["id"], []), no))
    if active_only:
        out = [p for p in out if p["variants"]]                 # a product with no size cannot be shown or bought
        for i, p in enumerate(out):
            p["no"] = i + 1
    return out


def product(con, pid):
    r = con.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    if not r:
        return None
    vs = con.execute("SELECT * FROM variants WHERE product_id=? ORDER BY position, id", (pid,)).fetchall()
    return _product(r, vs, r["position"])


def variant(con, vid):
    r = con.execute("""SELECT v.*, p.name AS pname, p.slug, p.active AS pactive, p.img_card_sm, p.oil
                       FROM variants v JOIN products p ON p.id=v.product_id WHERE v.id=?""", (vid,)).fetchone()
    if not r:
        return None
    v = dict(r)
    v["label"] = size_label(v)
    v["buyable"] = bool(v["active"] and v["pactive"])
    return v


# ---------------------------------------------------------------- cart (kept in the visitor's signed cookie)

def cart_lines(con, cart):
    """cart is {variant_id(str): qty}. Returns (lines, cleaned_cart). Lines for removed products drop out and
    quantities are cut down to what is in stock."""
    lines, clean = [], {}
    for vid, qty in (cart or {}).items():
        try:
            vid, qty = int(vid), int(qty)
        except (TypeError, ValueError):
            continue
        v = variant(con, vid)
        if not v or not v["buyable"] or qty < 1:
            continue
        if v["stock"] is not None:
            qty = min(qty, v["stock"])
        qty = min(qty, 20)
        if qty < 1:
            continue
        clean[str(vid)] = qty
        lines.append(dict(variant_id=vid, product_id=v["product_id"], name=v["pname"], slug=v["slug"], size=v["label"],
                          price=v["price"], qty=qty, line_total=v["price"] * qty, img=v["img_card_sm"], oil=v["oil"],
                          stock=v["stock"]))
    return lines, clean


def delivery_for(s, subtotal):
    fee = _int(s.get("delivery_fee"))
    free_over = _int(s.get("free_over"))
    if subtotal <= 0:
        return 0
    if free_over and subtotal >= free_over:
        return 0
    return max(fee, 0)


def _int(v, default=0):
    try:
        return int(float(str(v).replace(",", "").strip()))
    except (TypeError, ValueError):
        return default


# ---------------------------------------------------------------- orders

class OutOfStock(Exception):
    def __init__(self, name):
        super().__init__(name)
        self.name = name


def _order_number(con, prefix):
    prefix = re.sub(r"[^A-Za-z0-9]", "", prefix or "")[:6].upper() or "RO"
    day = time.strftime("%y%m%d")
    for _ in range(50):
        n = f"{prefix}-{day}-{secrets.randbelow(9000) + 1000}"
        if not con.execute("SELECT 1 FROM orders WHERE number=?", (n,)).fetchone():
            return n
    return f"{prefix}-{day}-{secrets.token_hex(4).upper()}"


def create_order(con, s, lines, customer, method, ip=""):
    """Places the order in one transaction: re-reads every price and stock level, takes the bottles out of
    stock and stores the order. Raises OutOfStock if a size ran out while the customer was checking out."""
    with tx(con):
        items, subtotal = [], 0
        for ln in lines:
            v = con.execute("""SELECT v.*, p.name AS pname, p.active AS pactive FROM variants v
                               JOIN products p ON p.id=v.product_id WHERE v.id=?""", (ln["variant_id"],)).fetchone()
            if not v or not v["active"] or not v["pactive"]:
                raise OutOfStock(ln["name"])
            if v["stock"] is not None:
                if v["stock"] < ln["qty"]:
                    raise OutOfStock(f'{v["pname"]} ({size_label(v)})')
                con.execute("UPDATE variants SET stock = stock - ? WHERE id=?", (ln["qty"], v["id"]))
            total = v["price"] * ln["qty"]
            subtotal += total
            items.append((v["product_id"], v["id"], v["pname"], size_label(v), v["price"], ln["qty"], total))
        delivery = delivery_for(s, subtotal)
        number = _order_number(con, s.get("order_prefix"))
        payment = {"cod": "unpaid", "bank": "awaiting"}[method]
        t = now()
        cur = con.execute(
            """INSERT INTO orders(number,token,created,updated,status,method,payment,name,phone,email,city,address,notes,
               subtotal,delivery,total,currency,ip) VALUES(?,?,?,?,'new',?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (number, secrets.token_urlsafe(18), t, t, method, payment, customer["name"], customer["phone"],
             customer["email"], customer["city"], customer["address"], customer["notes"], subtotal, delivery,
             subtotal + delivery, s.get("currency") or "Rs", ip))
        oid = cur.lastrowid
        for it in items:
            con.execute("""INSERT INTO order_items(order_id,product_id,variant_id,name,size,price,qty,line_total)
                           VALUES(?,?,?,?,?,?,?,?)""", (oid, *it))
    return order(con, oid)


def order(con, oid=None, number=None):
    r = con.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone() if oid is not None else \
        con.execute("SELECT * FROM orders WHERE number=?", (number,)).fetchone()
    if not r:
        return None
    o = dict(r)
    o["items"] = [dict(x) for x in con.execute("SELECT * FROM order_items WHERE order_id=? ORDER BY id", (o["id"],))]
    o["count"] = sum(i["qty"] for i in o["items"])
    return o


def restock(con, oid):
    """Puts an order's bottles back into stock, once."""
    with tx(con):
        o = con.execute("SELECT restocked FROM orders WHERE id=?", (oid,)).fetchone()
        if not o or o["restocked"]:
            return False
        for it in con.execute("SELECT variant_id, qty FROM order_items WHERE order_id=?", (oid,)).fetchall():
            con.execute("UPDATE variants SET stock = stock + ? WHERE id=? AND stock IS NOT NULL", (it["qty"], it["variant_id"]))
        con.execute("UPDATE orders SET restocked=1, updated=? WHERE id=?", (now(), oid))
    return True


def unrestock(con, oid):
    """An order that was cancelled is reopened: take its bottles out of stock again (if there are enough)."""
    with tx(con):
        o = con.execute("SELECT restocked FROM orders WHERE id=?", (oid,)).fetchone()
        if not o or not o["restocked"]:
            return True
        its = con.execute("SELECT oi.variant_id, oi.qty, v.stock FROM order_items oi LEFT JOIN variants v ON v.id=oi.variant_id WHERE oi.order_id=?", (oid,)).fetchall()
        for it in its:
            if it["stock"] is not None and it["stock"] < it["qty"]:
                return False
        for it in its:
            con.execute("UPDATE variants SET stock = stock - ? WHERE id=? AND stock IS NOT NULL", (it["qty"], it["variant_id"]))
        con.execute("UPDATE orders SET restocked=0, updated=? WHERE id=?", (now(), oid))
    return True


def set_order(con, oid, **fields):
    allowed = {"status", "payment", "method", "admin_note", "paid_at", "name", "phone", "email", "city", "address", "notes"}
    fields = {k: v for k, v in fields.items() if k in allowed}
    if not fields:
        return
    fields["updated"] = now()
    cols = ", ".join(f"{k}=?" for k in fields)
    con.execute(f"UPDATE orders SET {cols} WHERE id=?", (*fields.values(), oid))


def redirect_for(con, slug):
    """The current web address of a product whose address was changed (old links keep working)."""
    r = con.execute("SELECT p.slug FROM redirects r JOIN products p ON p.id=r.product_id WHERE r.old_slug=?", (slug,)).fetchone()
    return r["slug"] if r else None


def label(pairs, key):
    return dict(pairs).get(key, key)


def method_label(key):
    return METHODS.get(key, "Card (no longer offered)" if key == "card" else (key or "").capitalize())


# ---------------------------------------------------------------- customer reviews

REVIEW_NAME, REVIEW_BODY = 60, 1000                              # the longest name and review, in characters


def clean_review(name, body):
    """A name on one line and a review with at most one empty line in a row, without invisible control characters."""
    name = re.sub(r"\s+", " ", re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069]", " ", name or "")).strip()
    body = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\u202a-\u202e\u2066-\u2069]", "", (body or "").replace("\r\n", "\n"))
    return name, re.sub(r"\n{3,}", "\n\n", body).strip()


REVIEW_STATUSES = [("pending", "Waiting for approval"), ("approved", "On the site"), ("rejected", "Not approved")]
REVIEW_PHOTOS = 3


def _review(r):
    r = dict(r)
    try:
        r["photos"] = [x for x in json.loads(r["images"] or "[]") if isinstance(x, str)]
    except ValueError:
        r["photos"] = []
    return r


def reviews(con, product_id=None, limit=300, status=None):
    """The newest reviews first: of one product, or of all of them (with the product's name and address)."""
    where, args = [], []
    if product_id:
        where.append("r.product_id=?"); args.append(product_id)
    if status:
        where.append("r.status=?"); args.append(status)
    return [_review(r) for r in con.execute(
        "SELECT r.*, p.name AS product, p.slug AS slug FROM reviews r JOIN products p ON p.id=r.product_id "
        + ("WHERE " + " AND ".join(where) + " " if where else "") + "ORDER BY r.created DESC, r.id DESC LIMIT ?", (*args, limit)).fetchall()]


def review_counts(con):
    n = {r["status"]: r["n"] for r in con.execute("SELECT status, COUNT(*) AS n FROM reviews GROUP BY status")}
    return {k: n.get(k, 0) for k, _ in REVIEW_STATUSES}


def review_stars(rows):
    """(average, how many) of the reviews that gave stars, or None."""
    s = [r["rating"] for r in rows if r.get("rating")]
    return (round(sum(s) / len(s), 1), len(s)) if s else None
