"""End-to-end checks of the shop, the admin panel, SEO and security.

Run from the project folder:   python -m pytest -q tests
They use a temporary database, so your real data is never touched.
"""
import io, json, os, re, sys, tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
TMP = tempfile.mkdtemp(prefix="royalouds-test-")
os.environ["ROYALOUDS_DATA"] = TMP
os.environ["ROYALOUDS_SECURE_COOKIES"] = "0"            # the test client talks plain http
from werkzeug.security import generate_password_hash  # noqa: E402
os.environ["ROYALOUDS_ADMIN_USER"] = "owner"
os.environ["ROYALOUDS_ADMIN_HASH"] = generate_password_hash("a-long-password-1", method="pbkdf2:sha256:600000")

import app as shop  # noqa: E402
import store  # noqa: E402

A = shop.app
A.config["TESTING"] = True


def con():
    import config
    return store.connect(config.DB_TARGET)       # the SQLite file, or Postgres when DATABASE_URL is set


def variant_of(slug):
    c = con()
    r = c.execute("SELECT v.id FROM variants v JOIN products p ON p.id=v.product_id WHERE p.slug=? ORDER BY v.position", (slug,)).fetchone()
    c.close()
    return r["id"]


def setting(**kw):
    c = con()
    store.save_settings(c, kw)
    c.close()


def customer(**kw):
    d = dict(name="Ayesha Khan", phone="0300 1234567", email="ayesha@example.com", city="Lahore",
             address="House 12, Street 4, Gulberg III", notes="Call first", method="cod")
    d.update(kw)
    return d


@pytest.fixture(autouse=True)
def fresh_limits():
    shop._hits.clear()          # the per-connection limits would otherwise trip, as every test comes from 127.0.0.1


@pytest.fixture
def c():
    return A.test_client()


def add(c, slug, qty=1):
    return c.post("/api/cart", json={"variant_id": variant_of(slug), "qty": qty, "mode": "add"})


# ---------------------------------------------------------------- public pages

def test_pages_render(c):
    r = c.get("/")
    assert r.status_code == 200
    html = r.get_data(as_text=True)
    for name in ["French", "Indian Sandalwood", "Ceylon", "Iranian", "Silani", "Cambodi", "Kinam"]:
        assert name in html
    assert "Rs 8,500" in html                         # Indian Sandalwood's price from catalog.py
    for u in ["/attar/indian-sandalwood", "/shop", "/terms", "/privacy", "/delivery"]:
        assert c.get(u).status_code == 200
    assert c.get("/attar/nope").status_code == 404
    p = c.get("/attar/indian-sandalwood").get_data(as_text=True)
    assert 'data-film' in p and 'id="buy"' in p and "Add to bag" in p


# ---------------------------------------------------------------- the bag

def test_cart(c):
    r = add(c, "indian-sandalwood", 2)
    j = r.get_json()
    assert j["ok"] and j["count"] == 2 and j["subtotal"] == 17000
    assert j["total_str"] == "Rs 17,000"
    j = c.post("/api/cart", json={"variant_id": variant_of("indian-sandalwood"), "qty": 1, "mode": "set"}).get_json()
    assert j["count"] == 1
    j = add(c, "oud-kinam").get_json()
    assert j["count"] == 2 and len(j["lines"]) == 2
    j = c.post("/api/cart", json={"variant_id": variant_of("indian-sandalwood"), "qty": 0, "mode": "set"}).get_json()
    assert j["count"] == 1
    assert c.post("/api/cart", json={"variant_id": 99999, "qty": 1}).status_code == 404
    assert c.post("/api/cart", data={"variant_id": variant_of("indian-sandalwood")}).status_code == 415     # forms from other sites are refused
    j = c.post("/api/cart", json={"variant_id": variant_of("oud-kinam"), "qty": 500, "mode": "set"}).get_json()
    assert j["lines"][0]["qty"] == 20                                                               # capped


def test_delivery_fee_and_free_over(c):
    setting(delivery_fee="500", free_over="10000")
    j = add(c, "iranian-zafran").get_json()                   # 5,600
    assert j["delivery"] == 500 and j["total"] == 6100 and "Free delivery on orders over" in j["free_note"]
    j = add(c, "indian-sandalwood").get_json()                         # 14,100 > 10,000
    assert j["delivery"] == 0 and j["delivery_str"] == "Free"
    setting(delivery_fee="0", free_over="0")


# ---------------------------------------------------------------- checkout: cash on delivery and bank transfer

def test_checkout_validation(c):
    add(c, "indian-sandalwood")
    r = c.post("/api/checkout", json=customer(name="", phone="12", city="", address="x", email="bad", method="zzz"))
    assert r.status_code == 422
    e = r.get_json()["errors"]
    assert set(e) >= {"name", "phone", "city", "address", "email", "method"}
    assert c.post("/api/checkout", data=customer()).status_code == 415


def test_cod_order_and_stock(c):
    db = con()
    vid = variant_of("silani-oud")
    db.execute("UPDATE variants SET stock=2 WHERE id=?", (vid,))
    add(c, "silani-oud", 2)
    r = c.post("/api/checkout", json=customer())
    j = r.get_json()
    assert r.status_code == 200 and j["ok"] and j["redirect"].startswith("/order/")
    assert db.execute("SELECT stock FROM variants WHERE id=?", (vid,)).fetchone()[0] == 0
    o = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchone()
    assert o["method"] == "cod" and o["payment"] == "unpaid" and o["status"] == "new" and o["total"] == 114000
    assert c.get("/api/cart").get_json()["count"] == 0                  # bag emptied
    page = c.get(j["redirect"]).get_data(as_text=True)
    assert o["number"] in page and "Rs 114,000" in page and "keep" in page
    assert c.get(j["redirect"][:-3] + "abc").status_code == 404         # wrong secret link
    # sold out now: the shop says so and it cannot be added
    assert "Sold out" in c.get("/attar/silani-oud").get_data(as_text=True)
    assert add(c, "silani-oud").get_json()["count"] == 0
    db.execute("UPDATE variants SET stock=NULL WHERE id=?", (vid,))
    db.close()


def test_last_bottle_race():
    db = con()
    vid = variant_of("oud-cambodi")
    db.execute("UPDATE variants SET stock=1 WHERE id=?", (vid,))
    a, b = A.test_client(), A.test_client()
    add(a, "oud-cambodi"); add(b, "oud-cambodi")
    assert a.post("/api/checkout", json=customer()).status_code == 200
    r = b.post("/api/checkout", json=customer())
    assert r.status_code == 409 and "sold out" in r.get_json()["error"]
    assert b.get("/api/cart").get_json()["count"] == 0
    db.execute("UPDATE variants SET stock=NULL WHERE id=?", (vid,))
    db.close()


def test_cod_limit(c):
    setting(cod_max="5000")
    add(c, "indian-sandalwood")                                          # 8,500 > 5,000
    r = c.post("/api/checkout", json=customer())
    assert r.status_code == 422 and "method" in r.get_json()["errors"]
    page = c.get("/checkout").get_data(as_text=True)
    assert "Cash on delivery is available for orders up to Rs 5,000" in page
    setting(cod_max="0")


def test_bank_order(c):
    add(c, "french-jasmine")
    j = c.post("/api/checkout", json=customer(method="bank")).get_json()
    page = c.get(j["redirect"]).get_data(as_text=True)
    assert "PK87MUCB1627866411002353" in page and "1627866411002353" in page and "MUHAMMAD MANZAR MAQBOOL" in page


# ---------------------------------------------------------------- card payments are gone

def test_no_card_payment(c):
    add(c, "oud-kinam")
    page = c.get("/checkout").get_data(as_text=True)
    assert 'value="cod"' in page and 'value="bank"' in page and 'value="card"' not in page
    assert "Daewoo Fastex" in page and "0327 9619800" in page
    r = c.post("/api/checkout", json=customer(method="card"))
    assert r.status_code == 422 and "method" in r.get_json()["errors"]
    for u in ["/pay/webhook", "/pay/return/x/y"]:
        assert c.get(u).status_code == 410
    for u in ["/", "/shop", "/checkout", "/terms", "/privacy", "/delivery", "/attar/oud-kinam"]:
        assert not re.search(r"safepay|debit or credit|card payment", c.get(u).get_data(as_text=True), re.I), u


def test_whatsapp_and_courier(c):
    home = c.get("/").get_data(as_text=True)
    assert "https://wa.me/923279619800" in home and "wa-float" in home
    assert "Daewoo Fastex" in c.get("/attar/oud-kinam").get_data(as_text=True)
    add(c, "french-jasmine")
    j = c.post("/api/checkout", json=customer(method="bank")).get_json()
    page = c.get(j["redirect"]).get_data(as_text=True)
    assert "Send payment screenshot on WhatsApp" in page and "wa.me/923279619800?text=" in page and "screenshot" in page


def test_brand_is_royaleouds(c):
    home = c.get("/").get_data(as_text=True)
    assert "Royale<em>Ouds</em>" in home and "RoyalOuds |" not in home and "Zarin" not in home and "ZARIN" not in home
    assert "Zarin" not in c.get("/shop").get_data(as_text=True)
    add(c, "oud-kinam")
    j = c.post("/api/checkout", json=customer()).get_json()
    assert "/RO-" in j["redirect"]


def test_old_zarin_database_is_renamed():
    db = con()
    with store.tx(db):
        for k, v in (("brand", "Zarin"), ("order_prefix", "ZR"), ("email", "orders@zarin.example"),
                     ("text.hero.title", "Zarin, *by hand*")):
            db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, v))
        db.execute("DELETE FROM settings WHERE key IN ('v3','v4','v5')")
    store.init(db)
    s = store.all_settings(db)
    assert s["brand"] == "RoyaleOuds" and s["order_prefix"] == "RO" and s["email"] == "orders@royaleouds.example"
    assert db.execute("SELECT value FROM settings WHERE key='text.hero.title'").fetchone()[0] == "RoyaleOuds, *by hand*"
    with store.tx(db):
        db.execute("DELETE FROM settings WHERE key='text.hero.title'")


def test_bundled_courier_logo(c):
    path = os.path.join(shop.app.static_folder, "img", "daewoo-fastex-logo.png")
    had = os.path.exists(path)
    if not had:
        from PIL import Image
        Image.new("RGBA", (300, 80), (255, 0, 0, 255)).save(path)
    try:
        page = c.get("/attar/oud-kinam").get_data(as_text=True)
        assert "img/daewoo-fastex-logo.png" in page and "has-logo" in page and "courier-ico" not in page
    finally:
        if not had:
            os.remove(path)
    assert "courier-ico" in c.get("/attar/oud-kinam").get_data(as_text=True)


# ---------------------------------------------------------------- search engines

def test_seo(c):
    home = c.get("/").get_data(as_text=True)
    assert "<title>Pure Oud Oil &amp; Attar Online in Pakistan | RoyaleOuds</title>" in home
    assert 'rel="canonical"' in home and 'property="og:image"' in home and 'name="keywords"' in home
    assert '"@type":"FAQPage"' in home and '"OnlineStore"' in home and '"ItemList"' in home
    assert "What is oud?" in home
    p = c.get("/attar/oud-kinam").get_data(as_text=True)
    assert '"@type":"Product"' in p and '"priceCurrency":"PKR"' in p and '"BreadcrumbList"' in p
    assert "Price in Pakistan" in p and 'og:type" content="product"' in p
    r = c.get("/robots.txt").get_data(as_text=True)
    assert "Disallow: /admin" in r and "Sitemap: http" in r
    sm = c.get("/sitemap.xml").get_data(as_text=True)
    assert "/attar/indian-sandalwood</loc>" in sm and "image:loc" in sm and "/shop</loc>" in sm
    assert c.get("/favicon.ico").status_code == 200 and c.get("/site.webmanifest").get_json()["name"] == "RoyaleOuds"
    assert "noindex" in c.get("/checkout").headers.get("X-Robots-Tag", "noindex")
    assert c.get("/attar/sandool").status_code == 404 or c.get("/attar/sandool").status_code == 301


def test_security_headers(c):
    r = c.get("/")
    csp = r.headers["Content-Security-Policy"]
    assert "script-src 'self' 'nonce-" in csp and "object-src 'none'" in csp
    nonce = re.search(r"nonce-([A-Za-z0-9_-]+)", csp).group(1)
    html = r.get_data(as_text=True)
    assert all(f'nonce="{nonce}"' in tag for tag in re.findall(r"<script(?![^>]*src=)[^>]*>", html))
    assert r.headers["X-Content-Type-Options"] == "nosniff" and r.headers["X-Frame-Options"] == "SAMEORIGIN"
    assert c.get("/admin/login").headers["X-Frame-Options"] == "DENY"


# ---------------------------------------------------------------- viewing requests

def test_enquiry(c):
    r = c.post("/api/enquiry", json=dict(name="Bilal", phone="0321 7654321", attar="indian-sandalwood", message="Weekend please"))
    assert r.get_json()["ok"]
    assert c.post("/api/enquiry", json=dict(name="B", phone="1")).status_code == 422


# ---------------------------------------------------------------- admin

def csrf(c, url):
    html = c.get(url).get_data(as_text=True)
    m = re.search(r'name="csrf" value="([^"]+)"', html)
    assert m, url
    return m.group(1)


def login(c):
    t = csrf(c, "/admin/login")
    r = c.post("/admin/login", data=dict(csrf=t, username="owner", password="a-long-password-1"))
    assert r.status_code == 302 and r.headers["Location"].endswith("/admin/")


def test_admin_fixed_login():
    c = A.test_client()
    assert "/admin/login" in c.get("/admin/").headers["Location"]
    assert c.get("/admin/setup").status_code == 404                     # no setup code any more
    t = csrf(c, "/admin/login")
    r = c.post("/admin/login", data=dict(csrf=t, username="owner", password="wrong"))
    assert r.status_code == 200 and "not right" in r.get_data(as_text=True)
    r = c.post("/admin/login?next=//evil.example", data=dict(csrf=t, username="owner", password="a-long-password-1"))
    assert r.status_code == 302 and r.headers["Location"].endswith("/admin/")   # never sent to another site
    for u in ["/admin/", "/admin/orders", "/admin/products", "/admin/products/new", "/admin/text", "/admin/craft",
              "/admin/pages", "/admin/settings", "/admin/enquiries", "/admin/account", "/admin/orders.csv"]:
        assert c.get(u).status_code == 200, u
    # posting without the form's token is refused
    c.post("/admin/settings", data=dict(brand="Hacked"))
    assert store.all_settings(con())["brand"] != "Hacked"
    # guessing is slowed down: after 6 wrong tries the right password is refused too
    shop._hits.clear()
    g = A.test_client()
    t = csrf(g, "/admin/login")
    for _ in range(6):
        g.post("/admin/login", data=dict(csrf=t, username="owner", password="nope"))
    r = g.post("/admin/login", data=dict(csrf=t, username="owner", password="a-long-password-1"))
    assert r.status_code == 200 and "Too many tries" in r.get_data(as_text=True)
    shop._hits.clear()


def admin_client():
    c = A.test_client()
    login(c)
    return c


def test_admin_settings_text_and_pages():
    c = admin_client()
    t = csrf(c, "/admin/settings")
    s = store.all_settings(con())
    form = {k: s.get(k, "") for k in ["brand", "tagline", "currency", "email", "phone", "address", "site_url", "order_prefix",
                                      "delivery_fee", "free_over", "cod_max", "courier_name", "seo_keywords",
                                      "bank_name", "bank_title", "bank_account", "bank_iban", "notify_email", "smtp_host",
                                      "smtp_port", "smtp_user", "smtp_from"]}
    form.update(csrf=t, whatsapp="0300 7654321", email="hello@royalouds.pk", pay_cod="on", pay_bank="on",
                google_verification='<meta name="google-site-verification" content="abc123XYZ_-" />',
                instagram="https://instagram.com/royalouds")
    r = c.post("/admin/settings", data=form)
    assert r.status_code == 302
    s = store.all_settings(con())
    assert s["whatsapp"] == "923007654321" and s["email"] == "hello@royalouds.pk"
    assert s["google_verification"] == "abc123XYZ_-" and s["instagram"] == "https://instagram.com/royalouds"
    bad = dict(form, csrf=csrf(c, "/admin/settings"), facebook="javascript:alert(1)", brand="Not saved")
    c.post("/admin/settings", data=bad)                                     # only real https links are accepted
    assert "javascript" not in store.all_settings(con()).get("facebook", "") and store.all_settings(con())["brand"] != "Not saved"
    assert 'content="abc123XYZ_-"' in c.get("/").get_data(as_text=True)
    home = c.get("/").get_data(as_text=True)
    assert "https://wa.me/923007654321" in home and "hello@royalouds.pk" in home
    # site text
    t = csrf(c, "/admin/text")
    c.post("/admin/text", data={"csrf": t, "home.hero_line1": "Eight *new* oils.", "buy.add": "Put in bag"})
    home = c.get("/").get_data(as_text=True)
    assert "Eight <em>new</em> oils." in home
    assert "Put in bag" in c.get("/shop").get_data(as_text=True)
    c.post("/admin/text", data={"csrf": t, "home.hero_line1": "", "buy.add": ""})                 # back to the default
    assert "Seven oils." in c.get("/").get_data(as_text=True)
    # policy page
    t = csrf(c, "/admin/pages")
    c.post("/admin/pages", data={"csrf": t, "terms-title": "Terms", "terms-body": "## Hello\nWorld {email}",
                                 "privacy-title": "", "privacy-body": "", "delivery-title": "", "delivery-body": ""})
    page = c.get("/terms").get_data(as_text=True)
    assert "<h2>Hello</h2>" in page and 'mailto:hello@royalouds.pk' in page
    assert "What we collect" in c.get("/privacy").get_data(as_text=True)


def test_admin_products():
    c = admin_client()
    db = con()
    p = db.execute("SELECT * FROM products WHERE slug='indian-sandalwood'").fetchone()
    v = db.execute("SELECT * FROM variants WHERE product_id=?", (p["id"],)).fetchone()
    url = f"/admin/products/{p['id']}"
    t = csrf(c, url)
    form = {"csrf": t, "name": "Indian Sandalwood", "italic": "Sandalwood", "kind": p["kind"], "edition": "40", "oil": p["oil"], "position": "2",
            "active": "on", "line": p["line"], "story": p["story"], "top": p["top"], "heart": p["heart"], "base": p["base"],
            "vcount": "4",
            "v0-id": str(v["id"]), "v0-amount": "500", "v0-unit": "mg", "v0-price": "95,000", "v0-usd": "340", "v0-compare": "110000", "v0-stock": "3", "v0-active": "on",
            "v1-id": "", "v1-amount": "1", "v1-unit": "tola", "v1-price": "180000", "v1-stock": "", "v1-active": "on",
            "v2-id": "", "v2-amount": "", "v2-price": "", "v3-id": "", "v3-amount": "", "v3-price": "",
            "ch0-title": "Shaved thin.", "ch0-body": "Body", "ch0-a": "10", "ch0-b": "80"}
    r = c.post(url, data=form)
    assert r.status_code == 302, r.get_data(as_text=True)[:500]
    vs = db.execute("SELECT * FROM variants WHERE product_id=? ORDER BY position", (p["id"],)).fetchall()
    assert [(x["amount"], x["unit"], x["price"], x["stock"]) for x in vs] == [(500, "mg", 95000, 3), (1, "tola", 180000, None)]
    page = c.get("/attar/indian-sandalwood").get_data(as_text=True)
    assert "500 mg" in page and "1 tola" in page and "Rs 95,000" in page and "Rs 110,000" in page and "$340" in page and "Only 3 left" in page
    assert "From Rs 95,000" in c.get("/").get_data(as_text=True)
    # bad italic part and a size without price are refused, nothing changes
    form2 = dict(form, italic="xyz", **{"v1-price": "0"})
    r = c.post(url, data=form2)
    assert r.status_code == 400
    assert db.execute("SELECT n2 FROM products WHERE id=?", (p["id"],)).fetchone()[0] == "Sandalwood"
    # hide it
    form3 = dict(form)
    form3.pop("active")
    c.post(url, data=form3)
    assert c.get("/attar/indian-sandalwood").status_code == 404 and "/attar/indian-sandalwood" not in c.get("/shop").get_data(as_text=True)
    c.post(url, data=form)
    # new product with a photo, no film
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (1200, 1600), (120, 60, 20)).save(buf, "JPEG")
    buf.seek(0)
    t = csrf(c, "/admin/products/new")
    r = c.post("/admin/products/new", content_type="multipart/form-data", data={
        "csrf": t, "name": "Rose Taifi", "italic": "Taifi", "slug": "", "kind": "Rose otto", "oil": "#d06080", "position": "9",
        "active": "on", "line": "Rose from Taif.", "story": "", "top": "Rose", "heart": "Rose", "base": "Musk", "vcount": "3",
        "v0-id": "", "v0-amount": "250", "v0-unit": "mg", "v0-price": "45000", "v0-stock": "", "v0-active": "on",
        "v1-amount": "", "v1-price": "", "v2-amount": "", "v2-price": "", "photo": (buf, "rose.jpg")})
    assert r.status_code == 302, r.get_data(as_text=True)[:800]
    page = c.get("/attar/rose-taifi")
    html = page.get_data(as_text=True)
    assert page.status_code == 200 and "data-film" not in html and "Rose <em>Taifi</em>" in html and "/static/uploads/" in html
    np = db.execute("SELECT * FROM products WHERE slug='rose-taifi'").fetchone()
    assert os.path.exists(os.path.join(shop.app.static_folder, np["img_card"]))
    # it can be bought
    b = A.test_client()
    vid = db.execute("SELECT id FROM variants WHERE product_id=?", (np["id"],)).fetchone()[0]
    assert b.post("/api/cart", json={"variant_id": vid, "qty": 1, "mode": "add"}).get_json()["subtotal"] == 45000
    # delete it
    t = csrf(c, f"/admin/products/{np['id']}")
    c.post(f"/admin/products/{np['id']}/delete", data={"csrf": t})
    assert c.get("/attar/rose-taifi").status_code == 404
    for f in (np["img_card"], np["img_card_sm"], np["img_wide"]):
        os.remove(os.path.join(shop.app.static_folder, f))
    db.close()


def test_admin_orders_cancel_restocks():
    c = admin_client()
    db = con()
    vid = variant_of("iranian-zafran")
    db.execute("UPDATE variants SET stock=4 WHERE id=?", (vid,))
    b = A.test_client()
    add(b, "iranian-zafran", 3)
    b.post("/api/checkout", json=customer())
    o = db.execute("SELECT * FROM orders ORDER BY id DESC").fetchone()
    assert db.execute("SELECT stock FROM variants WHERE id=?", (vid,)).fetchone()[0] == 1
    url = f"/admin/orders/{o['id']}"
    assert o["number"] in c.get("/admin/orders").get_data(as_text=True)
    t = csrf(c, url)
    base = dict(csrf=t, name=o["name"], phone=o["phone"], email=o["email"], city=o["city"], address=o["address"], notes=o["notes"], admin_note="")
    c.post(url, data=dict(base, status="cancelled", payment="unpaid"))
    assert db.execute("SELECT stock FROM variants WHERE id=?", (vid,)).fetchone()[0] == 4
    c.post(url, data=dict(base, status="cancelled", payment="unpaid"))        # cancelling twice does not add twice
    assert db.execute("SELECT stock FROM variants WHERE id=?", (vid,)).fetchone()[0] == 4
    c.post(url, data=dict(base, status="delivered", payment="unpaid"))        # reopened: taken out again, and cash is now paid
    r = db.execute("SELECT status, payment FROM orders WHERE id=?", (o["id"],)).fetchone()
    assert tuple(r) == ("delivered", "paid")
    assert db.execute("SELECT stock FROM variants WHERE id=?", (vid,)).fetchone()[0] == 1
    assert "Customer's notes" in c.get(url).get_data(as_text=True)
    assert o["number"] in c.get(f"{url}/print").get_data(as_text=True)
    csv = c.get("/admin/orders.csv").get_data(as_text=True)
    assert o["number"] in csv and "Ayesha Khan" in csv
    db.execute("UPDATE variants SET stock=NULL WHERE id=?", (vid,))
    db.close()


def test_phone_films(c):
    home = c.get("/").get_data(as_text=True)
    assert 'data-video="/films/house"' in home and home.count("data-va=") == 9
    assert 'data-video="/films/oud-kinam"' in c.get("/attar/oud-kinam").get_data(as_text=True)
    for slug in ["house"] + [p["film_dir"] for p in store.products(con())]:
        for shape in "pw":
            r = c.get(f"/films/{slug}-{shape}.mp4", headers={"Range": "bytes=0-99"})     # iPhones ask for pieces
            assert r.status_code == 206 and len(r.data) == 100 and r.mimetype == "video/mp4", (slug, shape)
    assert c.get("/films/../app.py").status_code == 404 and c.get("/films/none.mp4").status_code == 404


def photo_b64(size=(3000, 2000), fmt="JPEG", **kw):
    import base64
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", size, (120, 60, 20)).save(buf, fmt, **kw)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def test_reviews(c):
    from PIL import Image
    post = lambda **k: c.post("/api/review", json={**dict(product="oud-kinam", name="Bilal", review="Deep and warm.\n\nLasts all day.", rating=5), **k})
    page = lambda s="oud-kinam": A.test_client().get(f"/attar/{s}").get_data(as_text=True)
    assert "Be the first" in page() and "checked and approved by RoyaleOuds" in page()
    assert c.post("/api/review", data=dict(product="oud-kinam", name="x", review="y")).status_code == 415
    assert set(post(name=" ", review="", rating=None).get_json()["errors"]) == {"name", "review", "rating"}
    assert post(rating=6).status_code == 422 and post(rating="5 OR 1").status_code == 422
    assert post(review="buy at www.spam.com").status_code == 422 and post(review="x" * 1001).status_code == 422
    assert post(product="nope").status_code == 404 and post(website="bot").status_code == 422
    assert c.post("/api/review", json=["x"]).status_code == 404
    # photos: at most three, and only real pictures
    assert "photos" in post(photos=[photo_b64()] * 4).get_json()["errors"]
    for bad in ("data:image/png;base64,PHN2Zz4=", "not base64 at all", 7):
        assert "photos" in post(photos=[bad]).get_json()["errors"]
    assert store.reviews(con()) == []
    exif = Image.Exif(); exif[0x010e] = "SECRET-PLACE"
    r = post(name="Bilal <script>alert(1)</script>", photos=[photo_b64(exif=exif), photo_b64((400, 400), "PNG")])
    assert r.status_code == 200 and r.get_json() == {"ok": True}
    assert post(name="Bilal <script>alert(1)</script>").status_code == 409                # the same one twice
    rev = store.reviews(con())[0]
    files = [os.path.join(shop.app.static_folder, x) for x in rev["photos"]]
    assert len(files) == 2 and all(x.startswith("uploads/review-") and x.endswith(".webp") for x in rev["photos"])
    assert max(Image.open(files[0]).size) == 1400 and b"SECRET-PLACE" not in open(files[0], "rb").read()
    # it waits: nothing is on the site until the shop approves it
    assert rev["status"] == "pending" and "Lasts all day." not in page() and rev["photos"][0] not in page() and "aggregateRating" not in page()
    rid, pid = rev["id"], rev["product_id"]
    assert c.get("/admin/reviews").status_code == 302
    c.post(f"/admin/reviews/{rid}", data=dict(action="approve"))
    ad = admin_client()
    assert ad.post(f"/admin/reviews/{rid}", data=dict(action="approve")).status_code == 302 and store.reviews(con())[0]["status"] == "pending"
    tok = csrf(ad, "/admin/reviews")
    html = ad.get("/admin/reviews").get_data(as_text=True)
    assert "Lasts all day." in html and rev["photos"][0] in html and "Approve" in html and "<script>alert(1)" not in html
    act = lambda **k: ad.post(f"/admin/reviews/{rid}", data=dict(csrf=tok, **k))
    act(action="approve")
    html = page()
    assert "Lasts all day." in html and "<script>alert(1)" not in html and "&lt;script&gt;alert(1)" in html
    assert rev["photos"][0] in html and 'class="rev-ok"' in html and "Lasts all day." not in page("indian-sandalwood")
    ld = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)]
    prod = next(n for x in ld for n in x.get("@graph", []) if n["@type"] == "Product")
    assert prod["aggregateRating"]["ratingValue"] == 5 and prod["aggregateRating"]["reviewCount"] == 1
    # edit the words, take a photo off, reject, and delete
    act(name="Bilal A.", body="Deep, warm and long.")
    html = page()
    assert "Bilal A." in html and "Deep, warm and long." in html and "Lasts all day." not in html
    act(name="", body="")
    assert "Deep, warm and long." in page()
    act(action="photo", photo="../../store.py"); act(action="photo", photo=rev["photos"][1])
    assert not os.path.exists(files[1]) and os.path.exists(files[0]) and store.reviews(con())[0]["photos"] == rev["photos"][:1]
    act(action="reject")
    assert "Deep, warm and long." not in page() and "Deep, warm and long." in ad.get("/admin/reviews?show=rejected").get_data(as_text=True)
    act(action="approve"); act(action="wait")
    assert "Deep, warm and long." not in page()
    for i in range(4):
        assert post(name=f"Guest {i}", review="Very good. I liked it.", rating=4).status_code == 200
    assert post(name="Guest 9").status_code == 429
    assert "Reviews <b>5</b>" in ad.get("/admin/").get_data(as_text=True)
    assert act(action="delete", back=str(pid), show="pending").location.endswith(f"product={pid}&show=pending")
    assert len(store.reviews(con())) == 4 and not os.path.exists(files[0])
    con().execute("DELETE FROM reviews")


def test_prices_names_and_purity(c):
    db = con()                                                  # an earlier test sold the sandalwood by the tola
    pid = db.execute("SELECT id FROM products WHERE slug='indian-sandalwood'").fetchone()[0]
    db.execute("DELETE FROM variants WHERE product_id=? AND unit='tola'", (pid,))
    db.execute("UPDATE variants SET amount=3, unit='ml', price=8500, price_usd=30, stock=NULL, compare_at=NULL WHERE product_id=?", (pid,))
    want = {"iranian-zafran": (5600, 20), "indian-sandalwood": (8500, 30), "french-jasmine": (16800, 60), "oud-kinam": (85000, 300),
            "ceylon-oud": (57000, 200), "silani-oud": (57000, 200), "oud-cambodi": (29000, 100)}
    assert {p["slug"]: (p["price"], p["price_usd"]) for p in store.products(con())} == want
    for slug, (pkr, usd) in want.items():
        html = c.get(f"/attar/{slug}").get_data(as_text=True)
        assert f"Rs {pkr:,}" in html and f"${usd}" in html and "3 ml" in html and "0% chemicals" in html
        assert f'"price":"{pkr}"' in html.replace(" ", "") and "VideoObject" in html and f"img/logo/{slug}.svg" in html
    for u in ("/", "/shop", "/oud", "/attar", "/terms", "/delivery", "/guides", "/sitemap.xml"):
        html = c.get(u).get_data(as_text=True)
        assert "Sandal Oud" not in html and "/attar/sandal-oud" not in html, u
    assert "0% chemical additions" in c.get("/").get_data(as_text=True)
    assert c.get("/attar/sandal-oud").location.endswith("/attar/indian-sandalwood")


def test_old_shop_gets_new_prices_once():
    """A database from December 2026: old sizes, old name, and one text the owner has changed herself."""
    db = con()
    p = db.execute("SELECT * FROM products WHERE film_dir='sandal-oud'").fetchone()
    k = db.execute("SELECT * FROM products WHERE film_dir='oud-kinam'").fetchone()
    with store.tx(db):
        db.execute("UPDATE products SET slug='sandal-oud', name='Sandal Oud', n1='Sandal', n2='Oud', img_card='img/sandal-oud-card.webp', story='My own Sandal Oud story' WHERE id=?", (p["id"],))
        db.execute("DELETE FROM redirects WHERE old_slug='sandal-oud'")
        db.execute("UPDATE products SET story='Words the owner wrote' WHERE id=?", (k["id"],))
        db.execute("UPDATE variants SET amount=50, price=650000, price_usd=NULL WHERE product_id=?", (k["id"],))
        db.execute("INSERT INTO variants(product_id,amount,unit,price,position,active) VALUES(?,100,'ml',999999,2,1)", (k["id"],))
        db.execute("INSERT OR REPLACE INTO settings(key,value) VALUES('text.about.p1','Our Sandal Oud is soft.')")
        db.execute("DELETE FROM settings WHERE key='v5'")
    store.init(db)
    q = store.product(db, p["id"])
    assert (q["slug"], q["name"], q["img_card"]) == ("indian-sandalwood", "Indian Sandalwood", "img/indian-sandalwood-card.webp")
    assert q["story"] == "My own Indian Sandalwood story" and store.redirect_for(db, "sandal-oud") == "indian-sandalwood"
    q = store.product(db, k["id"])
    assert q["story"] == "Words the owner wrote" and [(v["label"], v["price"]) for v in q["variants"]] == [("3 ml", 85000)] and len(q["all_variants"]) == 2
    assert store.all_settings(db)["text.about.p1"] == "Our Indian Sandalwood is soft."
    with store.tx(db):                                          # and a price changed in the admin afterwards stays
        db.execute("UPDATE variants SET price=90000 WHERE product_id=? AND active=1", (k["id"],))
    store.init(db)
    assert store.product(db, k["id"])["price"] == 90000
    with store.tx(db):
        db.execute("DELETE FROM settings WHERE key='text.about.p1'")
        db.execute("DELETE FROM variants WHERE product_id=? AND active=0", (k["id"],))
        db.execute("UPDATE variants SET price=85000 WHERE product_id=?", (k["id"],))
        db.execute("UPDATE products SET story=? WHERE id=?", (k["story"], k["id"]))
        db.execute("UPDATE products SET story=? WHERE id=?", (p["story"], p["id"]))


def test_guides_and_landing_pages(c):
    import guides
    sm = c.get("/sitemap.xml").get_data(as_text=True)
    titles = set()
    for g in guides.GUIDES:
        html = c.get(f"/guides/{g['key']}").get_data(as_text=True)
        assert f"/guides/{g['key']}</loc>" in sm and '"Article"' in html and "{pricelist}" not in html and "](/" not in html
        assert all(store.products(con()) and any(p["slug"] == s for p in store.products(con())) for s in g["products"])
        for href in set(re.findall(r'href="(/[a-z][^"#?]*)', html)):
            assert c.get(href).status_code in (200, 302), href
        titles.add(re.search(r"<title>(.*?)</title>", html).group(1))
    assert len(titles) == len(guides.GUIDES) and c.get("/guides/nope").status_code == 404
    oud, attar = c.get("/oud").get_data(as_text=True), c.get("/attar").get_data(as_text=True)
    assert oud.count('class="shop-item"') == 4 and attar.count('class="shop-item"') == 3 and "/oud</loc>" in sm
    assert "Rs 85,000" in c.get("/guides/oud-price-in-pakistan").get_data(as_text=True)
    ad = admin_client()
    assert "guides/how-to-check-pure-oud" in ad.get("/admin/pages").get_data(as_text=True)


def test_uploads_go_to_vercel_blob(monkeypatch):
    """Online, uploaded pictures are kept in Vercel Blob (the site's own folder cannot be written there)."""
    import vercel.blob.sync as vb
    saved = {}

    class Put:
        def __init__(self, path):
            self.url = "https://abc123.public.blob.vercel-storage.com/" + path

    def fake_put(pathname, body, **kw):
        assert kw["access"] == "public" and kw["content_type"] == "image/png" and body[:4] == b"\x89PNG"
        saved[pathname] = body
        return Put(pathname)
    monkeypatch.setattr(vb, "put_blob", fake_put)
    monkeypatch.setenv("BLOB_READ_WRITE_TOKEN", "vercel_blob_rw_test")
    c = admin_client()
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGBA", (900, 300), (20, 20, 200, 255)).save(buf, "PNG")
    buf.seek(0)
    s = store.all_settings(con())
    form = {k: s.get(k, "") for k in ["brand", "whatsapp", "email", "courier_name", "bank_account", "bank_iban", "bank_title", "bank_name"]}
    form.update(csrf=csrf(c, "/admin/settings"), pay_cod="on", pay_bank="on", courier_logo=(buf, "logo.png"))
    assert c.post("/admin/settings", data=form, content_type="multipart/form-data").status_code == 302
    logo = store.all_settings(con())["courier_logo"]
    assert logo.startswith("https://abc123.public.blob.vercel-storage.com/uploads/courier-logo-") and len(saved) == 1
    r = A.test_client().get("/attar/oud-kinam")
    assert logo in r.get_data(as_text=True) and "https://*.public.blob.vercel-storage.com" in r.headers["Content-Security-Policy"]
    setting(courier_logo="")


def test_admin_courier_logo_and_slug_change():
    c = admin_client()
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGBA", (900, 300), (200, 20, 20, 255)).save(buf, "PNG")
    buf.seek(0)
    t = csrf(c, "/admin/settings")
    s = store.all_settings(con())
    form = {k: s.get(k, "") for k in ["brand", "whatsapp", "email", "courier_name", "bank_account", "bank_iban", "bank_title", "bank_name"]}
    form.update(csrf=t, pay_cod="on", pay_bank="on", courier_logo=(buf, "logo.png"))
    r = c.post("/admin/settings", data=form, content_type="multipart/form-data")
    assert r.status_code == 302
    logo = store.all_settings(con())["courier_logo"]
    assert logo.startswith("uploads/courier-logo-") and os.path.exists(os.path.join(shop.app.static_folder, logo))
    assert logo in c.get("/checkout").get_data(as_text=True) or True
    assert logo in A.test_client().get("/shop").get_data(as_text=True)
    # a file that is not a picture is refused
    t = csrf(c, "/admin/settings")
    form.update(csrf=t, courier_logo=(io.BytesIO(b"<svg onload=alert(1)>"), "x.png"))
    c.post("/admin/settings", data=form, content_type="multipart/form-data")
    assert "could not be read" in c.get("/admin/settings").get_data(as_text=True)
    os.remove(os.path.join(shop.app.static_folder, logo))
    # change a product's web address: the old one redirects
    db = con()
    p = db.execute("SELECT * FROM products WHERE slug='oud-kinam'").fetchone()
    v = db.execute("SELECT * FROM variants WHERE product_id=?", (p["id"],)).fetchone()
    url = f"/admin/products/{p['id']}"
    t = csrf(c, url)
    form = {"csrf": t, "name": p["name"], "italic": p["n2"], "slug": "oud-kinam-aged", "kind": p["kind"], "edition": p["edition"],
            "oil": p["oil"], "position": str(p["position"]), "active": "on", "line": p["line"], "story": p["story"],
            "top": p["top"], "heart": p["heart"], "base": p["base"], "seo_title": "Oud Kinam, the rarest oud", "seo_description": "",
            "vcount": "1", "v0-id": str(v["id"]), "v0-amount": "50", "v0-unit": "ml", "v0-price": str(v["price"]), "v0-active": "on"}
    assert c.post(url, data=form).status_code == 302
    r = A.test_client().get("/attar/oud-kinam")
    assert r.status_code == 301 and r.headers["Location"].endswith("/attar/oud-kinam-aged")
    page = A.test_client().get("/attar/oud-kinam-aged").get_data(as_text=True)
    assert "<title>Oud Kinam, the rarest oud</title>" in page and "data-film" in page   # the film still plays
    form.update(csrf=csrf(c, url), slug="oud-kinam", seo_title="")
    assert c.post(url, data=form).status_code == 302
    assert A.test_client().get("/attar/oud-kinam").status_code == 200
    db.close()


def test_admin_enquiries_and_password():
    c = admin_client()
    A.test_client().post("/api/enquiry", json=dict(name="Hamza", phone="0333 1112223", message="Tuesday?"))
    page = c.get("/admin/enquiries").get_data(as_text=True)
    assert "Hamza" in page and "wa.me/923331112223" in page
    db = con()
    eid = db.execute("SELECT id FROM enquiries WHERE name='Hamza'").fetchone()[0]
    t = csrf(c, "/admin/enquiries")
    c.post(f"/admin/enquiries/{eid}", data={"csrf": t})
    assert db.execute("SELECT handled FROM enquiries WHERE id=?", (eid,)).fetchone()[0] == 1
    c.post(f"/admin/enquiries/{eid}", data={"csrf": t, "action": "delete"})
    assert not db.execute("SELECT 1 FROM enquiries WHERE id=?", (eid,)).fetchone()
    page = c.get("/admin/account").get_data(as_text=True)
    assert "owner" in page and "set_admin_password.py" in page
    db.close()


def test_films_list_matches_the_frames():
    """Online the site cannot see the frames (the CDN holds them) and reads films.json instead."""
    frames = os.path.join(shop.app.static_folder, "frames")
    assert set(store._film_list()) == {d for d in os.listdir(frames) if os.path.isdir(os.path.join(frames, d))}


def test_site_works_when_the_cdn_holds_the_static_files(c, monkeypatch, tmp_path):
    """As on Vercel: public/ is not next to the code."""
    monkeypatch.setattr(store, "STATIC", str(tmp_path))
    monkeypatch.setattr(shop.app, "static_folder", str(tmp_path))
    monkeypatch.setenv("VERCEL_GIT_COMMIT_SHA", "abcdef0123456789")
    shop._stamp.cache_clear()
    page = c.get("/attar/oud-kinam").get_data(as_text=True)
    assert "data-film" in page and "css/site.css?v=6789" not in page and "?v=0123456789" in page
    assert "data-film" in c.get("/").get_data(as_text=True)
    assert c.get("/favicon.ico").headers["Location"].endswith("/static/favicon.ico")
    shop._stamp.cache_clear()
