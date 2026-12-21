"""The shop's data: settings, editable text, products and their sizes, orders and viewing requests.

Everything lives in one SQLite file (data/royalouds.db by default). The first time the site starts it creates the
tables and fills them from catalog.py, so the site looks exactly as before until you change things in the admin.
"""
import json, os, re, secrets, sqlite3, time
from contextlib import contextmanager

import catalog, texts

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")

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
    "brand": "RoyalOuds",
    "tagline": "Attar and oud, blended by hand",
    "currency": "Rs",
    "whatsapp": "923279619800",
    "email": "orders@royalouds.example",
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
                     "Sandal Oud, sandalwood attar, French Jasmine attar, jasmine attar, Iranian Zafran, saffron attar, "
                     "zafran attar, best oud in Pakistan, oud Lahore, oud Karachi, oud Islamabad, oud gift, RoyalOuds, Royal Ouds, royal oud attar"),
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

def connect(path):
    con = sqlite3.connect(path, timeout=15, isolation_level=None)   # autocommit; transactions are explicit
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    return con


@contextmanager
def tx(con):
    """One write transaction. BEGIN IMMEDIATE takes the write lock at once, so two orders for the last bottle
    can never both succeed."""
    con.execute("BEGIN IMMEDIATE")
    try:
        yield con
        con.execute("COMMIT")
    except BaseException:
        con.execute("ROLLBACK")
        raise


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
    stock INTEGER, position INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1);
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
CREATE INDEX IF NOT EXISTS orders_created ON orders(created);
CREATE INDEX IF NOT EXISTS variants_product ON variants(product_id);
"""


def init(con):
    con.executescript(SCHEMA)
    cols = [r["name"] for r in con.execute("PRAGMA table_info(enquiries)")]
    if "handled" not in cols:                                   # enquiries table from an earlier version
        con.execute("ALTER TABLE enquiries ADD COLUMN handled INTEGER NOT NULL DEFAULT 0")
    cols = [r["name"] for r in con.execute("PRAGMA table_info(products)")]
    for c in ("seo_title", "seo_description", "film_dir"):      # products table from an earlier version
        if c not in cols:
            con.execute(f"ALTER TABLE products ADD COLUMN {c} TEXT NOT NULL DEFAULT ''")
    if not con.execute("SELECT 1 FROM settings WHERE key='seeded'").fetchone():
        seed(con)
    if not con.execute("SELECT 1 FROM settings WHERE key='v2'").fetchone():
        upgrade(con)
    if not con.execute("SELECT 1 FROM settings WHERE key='v3'").fetchone():
        upgrade_name(con)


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
    except sqlite3.OperationalError:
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
                     a["slug"], i + 1, now(), now()))
                con.execute("INSERT INTO variants(product_id,amount,unit,price,stock,position,active) VALUES(?,?,?,?,NULL,1,1)",
                            (cur.lastrowid, amount, unit, int(a["price"])))
        sandal = con.execute("SELECT id FROM products WHERE slug='sandal-oud'").fetchone()
        if sandal:                                   # links to the old name keep working
            con.execute("INSERT OR IGNORE INTO redirects(old_slug, product_id) VALUES('sandool', ?)", (sandal["id"],))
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
        s[r["key"]] = r["value"]
    return s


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

def has_film(folder):
    folder = re.sub(r"[^a-z0-9-]", "", folder or "")
    return bool(folder) and os.path.exists(os.path.join(STATIC, "frames", folder, "d-001.jpg")) and \
        os.path.exists(os.path.join(STATIC, "frames", folder, "p-001.jpg"))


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
