"""The admin panel, at /admin.

Orders, products (names, sizes in mg / g / ml / tola, prices, stock, photos, web addresses, SEO), every piece of
wording on the site, the FAQ, the craft steps, the policy pages, contact details, WhatsApp, delivery (Daewoo Fastex and
its logo), the two ways to pay (cash on delivery and bank transfer), bank details, search engine settings, e-mail
alerts and viewing requests are all managed here.

The login is fixed in config.py (only the password's hash is kept). Change it with: python set_admin_password.py
"""
import csv, io, json, os, re, secrets, time
from datetime import datetime
from functools import wraps

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort, Response
from werkzeug.security import check_password_hash

import config, guides, media, store, texts, notify
from app import db, S, order_link, rate_limited, client_ip, courier, app as _app

bp = Blueprint("admin", __name__, url_prefix="/admin")


# ---------------------------------------------------------------- first start, login and safety

SESSION_HOURS = 12          # a login lasts 12 hours, then the password is asked again


def stamp():
    """Changes whenever the password changes, so changing it logs out every device."""
    return (config.ADMIN_HASH or "")[-16:]


def logged_in():
    return (session.get("admin") == config.ADMIN_USER and secrets.compare_digest(str(session.get("admin_stamp", "")), stamp())
            and time.time() - float(session.get("admin_at", 0) or 0) < SESSION_HOURS * 3600)


def login_required(f):
    @wraps(f)
    def w(*a, **k):
        if not logged_in():
            return redirect(url_for("admin.login", next=request.path))
        return f(*a, **k)
    return w


@bp.app_template_global()
def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


@bp.before_request
def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf") or request.headers.get("X-CSRF") or ""
        if not session.get("csrf") or not secrets.compare_digest(sent, session["csrf"]):
            flash("That form had expired. Please try again.", "err")
            return redirect(request.url)


@bp.app_template_filter("wa_num")
def wa_num(phone):
    n = re.sub(r"\D", "", phone or "")
    return n[2:] if n.startswith("00") else ("92" + n[1:] if n.startswith("0") else n)


@bp.context_processor
def admin_ctx():
    new_orders = db().execute("SELECT COUNT(*) FROM orders WHERE status='new'").fetchone()[0] if logged_in() else 0
    new_enq = db().execute("SELECT COUNT(*) FROM enquiries WHERE handled=0").fetchone()[0] if logged_in() else 0
    new_rev = store.review_counts(db())["pending"] if logged_in() else 0
    return dict(new_rev=new_rev, ORDER_STATUSES=store.ORDER_STATUSES, PAYMENT_STATUSES=store.PAYMENT_STATUSES, METHODS=store.METHODS,
                label=store.label, method_label=store.method_label, new_orders=new_orders, new_enq=new_enq, UNITS=store.UNITS,
                when=lambda ts: datetime.fromtimestamp(ts).strftime("%d %b %Y, %H:%M") if ts else "")


def start_session(user):
    session.clear()
    session["admin"] = user
    session["admin_stamp"] = stamp()
    session["admin_at"] = time.time()
    session.permanent = True
    csrf_token()


def safe_next(nxt):
    """Only ever go back to a page of this admin panel after logging in."""
    return nxt if re.fullmatch(r"/admin(/[A-Za-z0-9_./-]*)?", nxt or "") and "//" not in nxt and ".." not in nxt else url_for("admin.dashboard")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if logged_in():
        return redirect(url_for("admin.dashboard"))
    if request.method == "POST":
        # at most 6 tries per connection in 15 minutes, and 40 an hour from everywhere together
        if rate_limited("login", 6, 900) or rate_limited("login-all", 40, 3600, key_extra="all"):
            _app.logger.warning("admin login blocked (too many tries) from %s", client_ip())
            flash("Too many tries. Wait 15 minutes and try again.", "err")
        else:
            user, pw = request.form.get("username", "").strip()[:60], request.form.get("password", "")[:200]
            ok_user = secrets.compare_digest(user.lower().encode(), config.ADMIN_USER.lower().encode())
            ok_pw = bool(config.ADMIN_HASH) and check_password_hash(config.ADMIN_HASH, pw)
            if ok_user and ok_pw:
                cart = session.get("cart")
                start_session(config.ADMIN_USER)
                if cart:
                    session["cart"] = cart
                _app.logger.info("admin logged in from %s", client_ip())
                return redirect(safe_next(request.args.get("next")))
            _app.logger.warning("admin login failed from %s", client_ip())
            time.sleep(0.6)                                  # slows down guessing
            flash("That username or password is not right.", "err")
    return render_template("admin/login.html")


@bp.post("/logout")
def logout():
    for k in ("admin", "admin_stamp", "admin_at"):
        session.pop(k, None)
    return redirect(url_for("admin.login"))


@bp.get("/account")
@login_required
def account():
    return render_template("admin/account.html", user=config.ADMIN_USER, hours=SESSION_HOURS)


# ---------------------------------------------------------------- dashboard

@bp.get("/")
@login_required
def dashboard():
    con, s = db(), S()
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    month = today.replace(day=1)
    q = lambda sql, *a: con.execute(sql, a).fetchone()[0]
    stats = dict(
        today=q("SELECT COUNT(*) FROM orders WHERE created>=?", today.timestamp()),
        new=q("SELECT COUNT(*) FROM orders WHERE status='new'"),
        awaiting=q("SELECT COUNT(*) FROM orders WHERE payment='awaiting' AND status!='cancelled'"),
        month=q("""SELECT COALESCE(SUM(total),0) FROM orders WHERE created>=? AND status!='cancelled'
                   AND (payment='paid' OR method='cod')""", month.timestamp()),
        enquiries=q("SELECT COUNT(*) FROM enquiries WHERE handled=0"),
    )
    recent = [store.order(con, r["id"]) for r in con.execute("SELECT id FROM orders ORDER BY created DESC LIMIT 8")]
    low = con.execute("""SELECT v.*, p.name AS pname, p.id AS pid FROM variants v JOIN products p ON p.id=v.product_id
                         WHERE v.stock IS NOT NULL AND v.stock<=3 AND v.active=1 AND p.active=1 ORDER BY v.stock""").fetchall()
    low = [dict(r, label=store.size_label(r)) for r in low]
    todo = []
    if re.sub(r"\D", "", s.get("whatsapp", "")) == "923000000000":
        todo.append(("Put in your real WhatsApp number", url_for("admin.settings") + "#store"))
    if s.get("email", "").endswith(".example"):
        todo.append(("Put in your real e-mail address", url_for("admin.settings") + "#store"))
    if not s.get("site_url"):
        todo.append(("Once you buy your domain, fill in your website address (used by Google, the sitemap and e-mail links)", url_for("admin.settings") + "#store"))
    if not courier()["logo"]:
        todo.append(("Upload the Daewoo Fastex logo (shown at checkout)", url_for("admin.settings") + "#delivery"))
    if not s.get("google_verification"):
        todo.append(("Connect Google Search Console so your site shows on Google", url_for("admin.settings") + "#seo"))
    if not notify.ready(s):
        todo.append(("Optional: set up e-mail alerts for new orders", url_for("admin.settings") + "#mail"))
    return render_template("admin/dashboard.html", stats=stats, recent=recent, low=low, todo=todo)


# ---------------------------------------------------------------- orders

@bp.get("/orders")
@login_required
def orders():
    con = db()
    where, args = [], []
    st, pay, qs = request.args.get("status", ""), request.args.get("payment", ""), request.args.get("q", "").strip()
    if st:
        where.append("status=?"); args.append(st)
    if pay:
        where.append("payment=?"); args.append(pay)
    if qs:
        where.append("(number LIKE ? OR name LIKE ? OR phone LIKE ? OR city LIKE ?)"); args += [f"%{qs}%"] * 4
    cond = " WHERE " + " AND ".join(where) if where else ""
    page = max(1, int(request.args.get("page", 1) or 1))
    total = con.execute("SELECT COUNT(*) FROM orders" + cond, args).fetchone()[0]
    ids = con.execute("SELECT id FROM orders" + cond + " ORDER BY created DESC LIMIT 50 OFFSET ?",
                      (*args, (page - 1) * 50)).fetchall()
    rows = [store.order(con, r["id"]) for r in ids]
    return render_template("admin/orders.html", rows=rows, total=total, page=page, pages=max(1, -(-total // 50)),
                           f=dict(status=st, payment=pay, q=qs))


@bp.get("/orders/<int:oid>")
@login_required
def order(oid):
    o = store.order(db(), oid) or abort(404)
    n = wa_num(o["phone"])
    from urllib.parse import quote
    msg = f"Hello {(o['name'] or '').split(' ')[0]}, this is {S().get('brand')} about your order {o['number']}."
    return render_template("admin/order.html", o=o, link=order_link(o), cust_wa=f"https://wa.me/{n}?text={quote(msg)}")


@bp.post("/orders/<int:oid>")
@login_required
def order_save(oid):
    con = db()
    o = store.order(con, oid) or abort(404)
    f = request.form
    status, payment = f.get("status", o["status"]), f.get("payment", o["payment"])
    if status not in dict(store.ORDER_STATUSES) or payment not in dict(store.PAYMENT_STATUSES):
        flash("Choose a status and a payment from the lists.", "err")
        return redirect(url_for("admin.order", oid=oid))
    if status == "cancelled" and o["status"] != "cancelled":
        store.restock(con, oid)
    elif status != "cancelled" and o["status"] == "cancelled":
        if not store.unrestock(con, oid):
            flash("Not enough stock is left to reopen this order. Raise the stock of its sizes first.", "err")
            return redirect(url_for("admin.order", oid=oid))
    if status == "delivered" and o["method"] == "cod" and payment == "unpaid":
        payment = "paid"
    fields = dict(status=status, payment=payment, admin_note=f.get("admin_note", "")[:4000])
    for k in ("name", "phone", "email", "city", "address", "notes"):
        if k in f:
            fields[k] = f.get(k, "").strip()[:600]
    if payment == "paid" and o["payment"] != "paid":
        fields["paid_at"] = time.time()
    store.set_order(con, oid, **fields)
    flash("Order saved.", "ok")
    return redirect(url_for("admin.order", oid=oid))


@bp.post("/orders/<int:oid>/delete")
@login_required
def order_delete(oid):
    o = store.order(db(), oid) or abort(404)
    if o["status"] != "cancelled":
        flash("Only cancelled orders can be deleted. Cancel it first.", "err")
        return redirect(url_for("admin.order", oid=oid))
    with store.tx(db()):
        db().execute("DELETE FROM orders WHERE id=?", (oid,))
    flash(f"Order {o['number']} deleted.", "ok")
    return redirect(url_for("admin.orders"))


@bp.get("/orders/<int:oid>/print")
@login_required
def order_print(oid):
    o = store.order(db(), oid) or abort(404)
    return render_template("admin/print.html", o=o)


@bp.get("/orders.csv")
@login_required
def orders_csv():
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Order", "Date", "Status", "Payment method", "Payment", "Name", "Phone", "Email", "City", "Address",
                "Notes", "Items", "Subtotal", "Delivery", "Total"])
    con = db()
    for r in con.execute("SELECT id FROM orders ORDER BY created DESC"):
        o = store.order(con, r["id"])
        w.writerow([o["number"], datetime.fromtimestamp(o["created"]).strftime("%Y-%m-%d %H:%M"),
                    store.label(store.ORDER_STATUSES, o["status"]), store.method_label(o["method"]),
                    store.label(store.PAYMENT_STATUSES, o["payment"]), o["name"], o["phone"], o["email"], o["city"],
                    o["address"], o["notes"], "; ".join(f"{i['qty']} x {i['name']} ({i['size']})" for i in o["items"]),
                    o["subtotal"], o["delivery"], o["total"]])
    # a cell starting with = + - @ would run as a formula when the file is opened in Excel: make it plain text
    rows = []
    for row in csv.reader(io.StringIO(out.getvalue())):
        rows.append([("'" + c) if c[:1] in ("=", "+", "-", "@", "\t", "\r") and not re.fullmatch(r"-?\d+", c) else c for c in row])
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    return Response("﻿" + out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=orders-{datetime.now():%Y-%m-%d}.csv"})


# ---------------------------------------------------------------- products

@bp.get("/products")
@login_required
def products():
    return render_template("admin/products.html", rows=store.products(db(), active_only=False))


@bp.post("/products/arrange")
@login_required
def products_arrange():
    con = db()
    with store.tx(con):
        for r in con.execute("SELECT id FROM products").fetchall():
            pos = request.form.get(f"pos-{r['id']}")
            if pos is not None:
                con.execute("UPDATE products SET position=?, active=? WHERE id=?",
                            (max(0, min(store._int(pos, 99), 999)), 1 if request.form.get(f"on-{r['id']}") else 0, r["id"]))
    flash("Order and visibility saved.", "ok")
    return redirect(url_for("admin.products"))


def blank_product():
    pos = db().execute("SELECT COALESCE(MAX(position),0)+1 FROM products").fetchone()[0]
    return dict(id=None, slug="", name="", n1="", n2="", kind="", line="", story="", top="", heart="", base="",
                oil="#e9a659", upright=False, edition="", chapters=[], img_card="", img_card_sm="", img_wide="",
                seo_title="", seo_description="", film_dir="", position=pos, active=True, film=False, all_variants=[])


def seo_default(p):
    """What Google is shown for a product when its own title and description are left empty."""
    from app import t, money_str
    price = ((t("pdp.from") + " ") if p.get("multi_price") else "") + money_str(p.get("price") or 0)
    return dict(title=t("seo.product_title", name=p.get("name") or "Product name", size=p.get("size") or "3 ml", kind=p.get("kind") or ""),
                desc=t("seo.product_desc", name=p.get("name") or "Product name", line=p.get("line") or "", size=p.get("size") or "",
                       kind=p.get("kind") or "", price=price))


@bp.route("/products/new", methods=["GET", "POST"])
@login_required
def product_new():
    if request.method == "POST":
        return save_product(None)
    p = blank_product()
    return render_template("admin/product.html", p=p, seo_default=seo_default(p))


@bp.route("/products/<int:pid>", methods=["GET", "POST"])
@login_required
def product_edit(pid):
    p = store.product(db(), pid) or abort(404)
    if request.method == "POST":
        return save_product(p)
    return render_template("admin/product.html", p=p, seo_default=seo_default(p))


def slugify(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")[:60]


def save_product(p):
    con, f = db(), request.form
    errors = []
    name = f.get("name", "").strip()[:80]
    italic = f.get("italic", "").strip()
    if not name:
        errors.append("The product needs a name.")
    if italic and not name.endswith(italic):
        errors.append(f"The italic part must be the end of the name (for example \"{name.split(' ')[-1] if name else 'Kinam'}\").")
    n2 = italic if italic and name.endswith(italic) and italic != name else ""
    n1 = name[: len(name) - len(n2)] if n2 else name
    slug = slugify(f.get("slug") or (p["slug"] if p else name))
    if not slug:
        errors.append("Choose a web address for the product (letters and numbers).")
    elif con.execute("SELECT 1 FROM products WHERE slug=? AND id!=?", (slug, p["id"] if p else 0)).fetchone():
        errors.append(f"Another product already uses the address /attar/{slug}. Choose another.")
    oil = f.get("oil", "#e9a659").strip()
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", oil):
        oil = "#e9a659"

    # sizes
    variants, keep_ids = [], []
    for i in range(max(0, min(store._int(f.get("vcount"), 0), 60))):
        g_ = lambda k: f.get(f"v{i}-{k}", "").strip()
        vid = store._int(g_("id"), 0) or None
        if g_("delete"):
            continue
        amount_s, price_s = g_("amount").replace(",", ""), g_("price").replace(",", "")
        if not amount_s and not price_s:
            continue
        try:
            amount = round(float(amount_s), 3)
            assert 0 < amount < 1_000_000
        except (ValueError, AssertionError, OverflowError):
            errors.append(f"Size {i + 1}: enter the amount as a number, such as 500.")
            continue
        price = store._int(price_s, -1)
        if not 0 < price < 1_000_000_000:
            errors.append(f"Size {i + 1}: enter a price above 0, in rupees, without decimals.")
            continue
        unit = g_("unit") if g_("unit") in store.UNITS else "mg"
        dollars = store._int(g_("usd"), 0)
        dollars = dollars if 0 < dollars < 10_000_000 else None
        compare = store._int(g_("compare"), 0) or None
        if compare is not None and compare >= 1_000_000_000:
            compare = None
        if compare is not None and compare <= price:
            compare = None
        stock_s = g_("stock")
        stock = None if stock_s == "" else max(0, min(store._int(stock_s, 0), 1_000_000))
        variants.append(dict(id=vid, amount=amount, unit=unit, price=price, price_usd=dollars, compare_at=compare, stock=stock,
                             active=1 if g_("active") else 0, position=len(variants) + 1))
    active = 1 if f.get("active") else 0
    if active and not any(v["active"] for v in variants):
        errors.append("Add at least one size with a price (or untick \"Show on the site\").")

    # the words over the film
    chapters = []
    for i in range(3):
        title, body = f.get(f"ch{i}-title", "").strip(), f.get(f"ch{i}-body", "").strip()
        if title or body:
            a, b = store._int(f.get(f"ch{i}-a"), 10 + i * 78), store._int(f.get(f"ch{i}-b"), 80 + i * 78)
            a, b = max(1, min(a, 240)), max(1, min(b, 240))
            chapters.append(dict(a=min(a, b), b=max(a, b), title=title[:120], body=body[:400]))

    photo, wide = request.files.get("photo"), request.files.get("wide")
    has_photo = photo and photo.filename
    if not p and not has_photo:
        errors.append("Add a photo of the bottle for a new product.")

    if errors:
        for e in errors:
            flash(e, "err")
        draft = dict(p or blank_product())
        draft.update(name=name, n1=n1, n2=n2, slug=slug, oil=oil, active=bool(active), chapters=chapters or draft.get("chapters", []),
                     **{k: f.get(k, "") for k in ("kind", "line", "story", "top", "heart", "base", "edition", "seo_title", "seo_description")})
        draft["all_variants"] = [dict(v, label=store.size_label(v), sold_out=False) for v in variants]
        return render_template("admin/product.html", p=draft, seo_default=seo_default(draft)), 400

    imgs = {}
    try:
        if has_photo:
            imgs.update(save_image(photo, slug, {"img_card": (900, 1200), "img_card_sm": (480, 640)}))
            if not wide or not wide.filename:
                if not p or not p.get("img_wide") or p["img_wide"] == p.get("img_card"):
                    photo.stream.seek(0)
                    imgs.update(save_image(photo, slug, {"img_wide": (1600, 1000)}))
        if wide and wide.filename:
            imgs.update(save_image(wide, slug, {"img_wide": (1600, 1000)}))
    except ValueError as e:
        flash(str(e), "err")
        return redirect(request.url)

    fields = dict(name=name, n1=n1, n2=n2, oil=oil, upright=1 if f.get("upright") else 0, active=active,
                  position=max(0, min(store._int(f.get("position"), 99), 999)), chapters=json.dumps(chapters), updated=time.time(),
                  slug=slug, seo_title=f.get("seo_title", "").strip()[:70], seo_description=f.get("seo_description", "").strip()[:320],
                  **{k: f.get(k, "").strip()[:3000] for k in ("kind", "line", "story", "top", "heart", "base", "edition")})
    fields.update(imgs)
    with store.tx(con):
        if p:
            pid = p["id"]
            if slug != p["slug"]:                       # new web address: the old one keeps working (301 redirect)
                con.execute("INSERT OR REPLACE INTO redirects(old_slug, product_id) VALUES(?,?)", (p["slug"], pid))
                con.execute("DELETE FROM redirects WHERE old_slug=?", (slug,))
            if not p.get("film_dir"):
                fields["film_dir"] = p["slug"]
            con.execute(f"UPDATE products SET {', '.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), pid))
        else:
            fields.update(created=time.time(), film_dir=slug)
            cur = con.execute(f"INSERT INTO products({', '.join(fields)}) VALUES({', '.join('?' for _ in fields)})", tuple(fields.values()))
            pid = cur.lastrowid
        existing = {r["id"] for r in con.execute("SELECT id FROM variants WHERE product_id=?", (pid,))}
        for v in variants:
            vals = (v["amount"], v["unit"], v["price"], v["compare_at"], v["stock"], v["active"], v["position"], v["price_usd"])
            if v["id"] in existing:
                con.execute("UPDATE variants SET amount=?,unit=?,price=?,compare_at=?,stock=?,active=?,position=?,price_usd=? WHERE id=?", (*vals, v["id"]))
                keep_ids.append(v["id"])
            else:
                cur = con.execute("INSERT INTO variants(amount,unit,price,compare_at,stock,active,position,price_usd,product_id) VALUES(?,?,?,?,?,?,?,?,?)", (*vals, pid))
                keep_ids.append(cur.lastrowid)
        for vid in existing - set(keep_ids):
            con.execute("DELETE FROM variants WHERE id=?", (vid,))
    flash(f"{name} saved." + (f" Its new address is /attar/{slug}; the old one sends visitors there." if p and slug != p["slug"] else ""), "ok")
    return redirect(url_for("admin.product_edit", pid=pid))


@bp.post("/products/<int:pid>/delete")
@login_required
def product_delete(pid):
    p = store.product(db(), pid) or abort(404)
    with store.tx(db()):
        db().execute("DELETE FROM products WHERE id=?", (pid,))
    flash(f"{p['name']} deleted. Past orders still show it.", "ok")
    return redirect(url_for("admin.products"))


def read_image(file):
    """Opens an uploaded picture safely: only real JPG, PNG or WebP pictures (checked by reading them, not by the
    file name), not too many pixels, and every picture is saved again by the site so nothing hidden survives."""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        raise ValueError("Pictures must be JPG, PNG or WebP files.")
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 60_000_000
    data = file.read()
    try:
        im = Image.open(io.BytesIO(data))
        if im.format not in ("JPEG", "PNG", "WEBP"):
            raise ValueError
        im.load()
        im = ImageOps.exif_transpose(im)
    except Exception:
        raise ValueError("That file could not be read as a JPG, PNG or WebP picture.")
    return im


def save_logo(file):
    """The courier logo: kept whole (not cropped), with its transparency, at most 600 x 200."""
    from PIL import Image
    im = read_image(file).convert("RGBA")
    im.thumbnail((600, 200), Image.LANCZOS)
    name = f"courier-logo-{int(time.time())}{secrets.randbelow(1000):03d}.png"
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return media.save(name, buf.getvalue())


def save_image(file, slug, sizes):
    """Saves an uploaded photo as WebP in each size (cropped to fill). Returns {field: where it was saved}."""
    im = read_image(file)
    from PIL import Image, ImageOps
    slug = slugify(slug) or "photo"
    stamp_ = f"{int(time.time())}{secrets.randbelow(1000):03d}"
    out = {}
    im = im.convert("RGB")
    for field, (w, h) in sizes.items():
        pic = ImageOps.fit(im, (w, h), Image.LANCZOS, centering=(0.5, 0.45))
        name = f"{slug}-{field.replace('img_', '').replace('_', '-')}-{stamp_}.webp"
        buf = io.BytesIO()
        pic.save(buf, "WEBP", quality=84, method=5)
        out[field] = media.save(name, buf.getvalue())
    return out


# ---------------------------------------------------------------- wording, craft and policy pages

@bp.route("/text", methods=["GET", "POST"])
@login_required
def text():
    s = S()
    if request.method == "POST":
        vals = {}
        for k in texts.DEFAULTS:
            if k in request.form:
                v = request.form[k].strip()
                vals["text." + k] = "" if v == texts.DEFAULTS[k] else v[:3000]
        store.save_settings(db(), vals)
        flash("Site text saved.", "ok")
        return redirect(url_for("admin.text") + (("#" + request.form.get("group")) if request.form.get("group") else ""))
    cur = store.text_overrides(s)
    return render_template("admin/text.html", groups=texts.GROUPS, cur=cur)


@bp.route("/craft", methods=["GET", "POST"])
@login_required
def craft():
    items = store.craft(S())
    if request.method == "POST":
        new = []
        for i, it in enumerate(items):
            title, body = request.form.get(f"t{i}", "").strip()[:80], request.form.get(f"b{i}", "").strip()[:400]
            img_ = it.get("img")
            up = request.files.get(f"i{i}")
            if up and up.filename:
                try:
                    img_ = save_image(up, f"craft-{i + 1}", {"x": (720, 900)})["x"]
                except ValueError as e:
                    flash(str(e), "err")
                    return redirect(url_for("admin.craft"))
            new.append(dict(title=title or it["title"], body=body or it["body"], img=img_))
        store.save_settings(db(), {"craft": json.dumps(new)})
        flash("The craft section is saved.", "ok")
        return redirect(url_for("admin.craft"))
    return render_template("admin/craft.html", items=items)


def all_pages():
    """The policy pages, then the guides: {address: (title, text)}."""
    return {**texts.PAGES, **{g["key"]: (g["title"], g["body"]) for g in guides.GUIDES}}


@bp.route("/pages", methods=["GET", "POST"])
@login_required
def pages():
    s = S()
    if request.method == "POST":
        vals = {}
        for k, (title, body) in all_pages().items():
            t_, b_ = request.form.get(f"{k}-title", "").strip(), request.form.get(f"{k}-body", "").replace("\r\n", "\n").strip()
            vals[f"page.{k}.title"] = "" if t_ == title else t_[:120]
            vals[f"page.{k}.body"] = "" if b_ == body else b_[:30000]
        store.save_settings(db(), vals)
        flash("Pages saved.", "ok")
        return redirect(url_for("admin.pages"))
    pg = {k: (s.get(f"page.{k}.title") or v[0], s.get(f"page.{k}.body") or v[1]) for k, v in all_pages().items()}
    return render_template("admin/pages.html", pg=pg, guide_keys=set(guides.BY_KEY))


# ---------------------------------------------------------------- settings

SETTING_FIELDS = {
    "brand": 80, "tagline": 160, "currency": 10, "whatsapp": 30, "email": 160, "phone": 40, "address": 200,
    "site_url": 200, "order_prefix": 6, "delivery_fee": 12, "free_over": 12, "cod_max": 12, "courier_name": 60,
    "seo_title": 70, "seo_keywords": 1000, "google_verification": 300, "bing_verification": 300,
    "instagram": 200, "facebook": 200, "tiktok": 200, "youtube": 200,
    "bank_name": 80, "bank_title": 120, "bank_account": 40, "bank_iban": 40,
    "notify_email": 160, "smtp_host": 160, "smtp_port": 6, "smtp_user": 160, "smtp_password": 200, "smtp_from": 160,
}
CHECKS = ("pay_cod", "pay_bank", "smtp_ssl", "email_customers")


@bp.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    s = S()
    if request.method == "POST":
        f, vals, errs = request.form, {}, []
        for k, n in SETTING_FIELDS.items():
            if k in f:
                vals[k] = f.get(k, "").strip()[:n]
        for k in CHECKS:
            vals[k] = "1" if f.get(k) else "0"
        if not vals.get("smtp_password"):                          # left blank = keep the saved one
            vals.pop("smtp_password", None)
        if f.get("clear_smtp_password"):
            vals["smtp_password"] = ""
        wn = re.sub(r"\D", "", vals.get("whatsapp", ""))
        if wn.startswith("00"):
            wn = wn[2:]
        if wn.startswith("0"):
            wn = "92" + wn[1:]
        if vals.get("whatsapp") is not None:
            if len(wn) < 10:
                errs.append("The WhatsApp number looks too short. Write it like 0300 1234567 or 92 300 1234567.")
            vals["whatsapp"] = wn
        for k in ("delivery_fee", "free_over", "cod_max"):
            if k in vals:
                vals[k] = str(max(0, store._int(vals[k], 0)))
        su = vals.get("site_url", "")
        if su and not re.fullmatch(r"https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(:\d+)?/?", su):
            errs.append("The website address must look like https://yourdomain.pk (just the address, starting with https://).")
            su = S().get("site_url", "")
        vals["site_url"] = su.rstrip("/")
        for k in ("instagram", "facebook", "tiktok", "youtube"):
            if vals.get(k) and not re.fullmatch(r"https://[^\s<>\"']+", vals[k]):
                errs.append(f"The {k.capitalize()} link must be a full address starting with https://")
                vals.pop(k)
        for k in ("google_verification", "bing_verification"):
            v = vals.get(k, "")
            m = re.search(r'content=["\']([^"\']+)', v)          # the whole <meta ...> tag pasted: keep only the code
            vals[k] = re.sub(r"[^A-Za-z0-9_\-=]", "", m.group(1) if m else v)[:100]
        vals["seo_keywords"] = ", ".join(x.strip() for x in re.split(r"[,\n]", vals.get("seo_keywords", "")) if x.strip())[:1000]
        vals["courier_name"] = vals.get("courier_name", "").strip() or "Daewoo Fastex"
        up = request.files.get("courier_logo")
        if up and up.filename:
            try:
                vals["courier_logo"] = save_logo(up)
            except ValueError as e:
                errs.append(str(e))
        if f.get("clear_courier_logo"):
            vals["courier_logo"] = ""
        vals["order_prefix"] = re.sub(r"[^A-Za-z0-9]", "", vals.get("order_prefix", "RO")).upper() or "RO"
        if vals.get("email") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", vals["email"]):
            errs.append("The shop e-mail address looks incomplete.")
        if not any(vals.get(k) == "1" for k in ("pay_cod", "pay_bank")):
            errs.append("Keep at least one way to pay switched on.")
        if errs:
            for e in errs:
                flash(e, "err")
            return redirect(url_for("admin.settings"))
        store.save_settings(db(), vals)
        flash("Settings saved.", "ok")
        return redirect(url_for("admin.settings") + "#" + f.get("section", "store"))
    return render_template("admin/settings.html", mail_ready=notify.ready(s))


@bp.post("/settings/test-email")
@login_required
def test_email():
    s = S()
    to = (s.get("notify_email") or s.get("email") or "").strip()
    err = notify.send(s, to, f"{s.get('brand')}: test e-mail", "E-mail alerts are working. New orders will arrive like this.", wait=True)
    flash(f"Could not send the test e-mail: {err}" if err else f"Test e-mail sent to {to}.", "err" if err else "ok")
    return redirect(url_for("admin.settings") + "#mail")


# ---------------------------------------------------------------- viewing requests

# ---------------------------------------------------------------- customer reviews

@bp.get("/reviews")
@login_required
def reviews():
    ps = store.products(db(), active_only=False)
    pid = request.args.get("product", "")
    pid = int(pid) if pid.isdigit() and len(pid) < 10 else None
    show = request.args.get("show", "")
    show = show if show in dict(store.REVIEW_STATUSES) else "pending"
    return render_template("admin/reviews.html", rows=store.reviews(db(), pid, 500, show), products=ps, pid=pid, show=show,
                           counts=store.review_counts(db()), REVIEW_STATUSES=store.REVIEW_STATUSES)


@bp.post("/reviews/<int:rid>")
@login_required
def review_update(rid):
    back = request.form.get("back", "")
    show = request.form.get("show", "")
    back = redirect(url_for("admin.reviews", product=back if back.isdigit() else None, show=show if show in dict(store.REVIEW_STATUSES) else None))
    r = db().execute("SELECT * FROM reviews WHERE id=?", (rid,)).fetchone()
    if not r:
        flash("That review no longer exists.", "err")
        return back
    action, photos = request.form.get("action"), store._review(r)["photos"]
    if action in ("approve", "reject", "wait"):
        new = {"approve": "approved", "reject": "rejected", "wait": "pending"}[action]
        db().execute("UPDATE reviews SET status=? WHERE id=?", (new, rid))
        flash({"approve": f"Approved. {r['name']}'s review is on the site now, marked verified.", "reject": "Not approved. It will not be shown on the site.",
               "wait": "Taken off the site. It is waiting for approval again."}[action], "ok")
        return back
    if action == "photo":                                       # take one photo off a review
        gone = request.form.get("photo", "")
        if gone in photos:
            db().execute("UPDATE reviews SET images=? WHERE id=?", (json.dumps([x for x in photos if x != gone]), rid))
            media.remove(gone)
            flash("Photo removed.", "ok")
        return back
    if action == "delete":
        db().execute("DELETE FROM reviews WHERE id=?", (rid,))
        for x in photos:
            media.remove(x)
        flash("Review deleted.", "ok")
        return back
    name, body = store.clean_review(request.form.get("name"), request.form.get("body"))
    if not name or not body or len(name) > store.REVIEW_NAME or len(body) > store.REVIEW_BODY:
        flash(f"Not saved: a review needs a name (up to {store.REVIEW_NAME} characters) and text (up to {store.REVIEW_BODY}).", "err")
        return back
    db().execute("UPDATE reviews SET name=?, body=?, edited=? WHERE id=?", (name, body, time.time(), rid))
    flash("Review saved.", "ok")
    return back


@bp.get("/enquiries")
@login_required
def enquiries():
    rows = db().execute("SELECT * FROM enquiries ORDER BY handled, created DESC LIMIT 500").fetchall()
    names = {p["slug"]: p["name"] for p in store.products(db(), active_only=False)}
    return render_template("admin/enquiries.html", rows=rows, names=names)


@bp.post("/enquiries/<int:eid>")
@login_required
def enquiry_update(eid):
    if request.form.get("action") == "delete":
        db().execute("DELETE FROM enquiries WHERE id=?", (eid,))
        flash("Request deleted.", "ok")
    else:
        db().execute("UPDATE enquiries SET handled = 1 - handled WHERE id=?", (eid,))
    return redirect(url_for("admin.enquiries"))
