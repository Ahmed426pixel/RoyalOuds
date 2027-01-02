"""RoyaleOuds: the public shop. The admin panel lives in admin.py and is mounted at /admin."""
import base64, binascii, functools, hashlib, json, logging, os, re, secrets, sys, time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from flask import Flask, render_template, request, jsonify, abort, g, url_for, redirect, send_from_directory, session
from markupsafe import Markup, escape
from werkzeug.middleware.proxy_fix import ProxyFix

import config, catalog, guides, media, store, texts, notify

sys.modules.setdefault("app", sys.modules[__name__])   # so admin.py shares this module when run as a script

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("royalouds")

# Pictures, scripts and the film frames live in public/static/: Vercel serves that folder straight from its CDN at
# /static/..., and on your computer Flask serves the same folder at the same address. (A checkout that still has
# them in static/ works too; then the site itself serves them.)
app = Flask(__name__, static_folder=store.STATIC, static_url_path="/static")
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.jinja_env.trim_blocks = True
if config.ONLINE_READ_ONLY and not config.DATABASE_URL:
    raise RuntimeError("No database: on Vercel, open the project → Storage → connect a Neon (Postgres) database, "
                       "so DATABASE_URL is set, then redeploy. (Vercel cannot keep the site's SQLite file.)")
if not config.ONLINE_READ_ONLY:
    if not config.DATABASE_URL:
        os.makedirs(config.DATA_DIR, exist_ok=True)
    if not media.blob_ready():
        os.makedirs(media.UPLOADS, exist_ok=True)

with store.connect(config.DB_TARGET) as _c:
    store.init(_c)
    if os.environ.get("ROYALOUDS_SECRET"):
        _secret = os.environ["ROYALOUDS_SECRET"]
    elif config.DATABASE_URL:
        _secret = store.secret_key(_c)                  # shared by every copy of the site online
    else:
        _secret = config.secret_key()

app.config.update(
    SECRET_KEY=_secret,
    MAX_CONTENT_LENGTH=25 * 1024 * 1024,            # admin photo uploads; public forms are limited below
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=config.SECURE_COOKIES,
    SESSION_COOKIE_NAME="royalouds_session",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30,
)


# ---------------------------------------------------------------- per-request data

def db():
    if "db" not in g:
        g.db = store.connect(config.DB_TARGET)
    return g.db


@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d:
        d.close()


def S():
    """All settings for this request (read once)."""
    if "s" not in g:
        g.s = store.all_settings(db())
        g.t = store.text_overrides(g.s)
    return g.s


def fill(text, kw):
    s = S()
    base = {"brand": s.get("brand", ""), "year": str(datetime.now().year), "email": s.get("email", ""),
            "whatsapp": wa_local(), "courier": s.get("courier_name") or "Daewoo Fastex"}
    if "{prices}" in text:
        base["prices"] = ", ".join(f"{n} {r}" + (f" ({d})" if d else "") for n, _, r, d in price_lines())
    base.update({k: str(v) for k, v in kw.items()})
    return re.sub(r"\{(\w+)\}", lambda m: base.get(m.group(1), m.group(0)), text)


def t(key, **kw):
    S()
    return fill(g.t.get(key) or texts.DEFAULTS.get(key, key), kw)


def rich(text):
    """Escapes text, then turns *words* into italic."""
    return Markup(re.sub(r"\*([^*\n]+)\*", r"<em>\1</em>", str(escape(text))))


def tr(key, **kw):
    return rich(t(key, **kw))


def money_str(v):
    return f"{S().get('currency') or 'Rs'} {int(v or 0):,}"


@app.template_filter("usd")
def usd(v):
    return f"${int(v):,}" if v else ""


def price_lines():
    """[(name, size, 'Rs 5,600', '$20')] of every oil, cheapest first."""
    return [(p["name"], p["size"], money_str(p["price"]), usd(p["price_usd"])) for p in sorted(products(), key=lambda p: p["price"])]


def wa_number():
    n = re.sub(r"\D", "", S().get("whatsapp") or "")
    if n.startswith("00"):
        n = n[2:]
    if n.startswith("0"):
        n = "92" + n[1:]
    return n


def wa_local():
    """The WhatsApp number as people in Pakistan write it: 0327 9619800."""
    n = wa_number()
    if n.startswith("92") and len(n) == 12:
        return f"0{n[2:5]} {n[5:]}"
    return f"+{n}" if n else ""


def wa(text=""):
    u = f"https://wa.me/{wa_number()}"
    if text:
        from urllib.parse import quote
        u += "?text=" + quote(text)
    return u


class Cfg:
    """The old config names (cfg.BRAND, cfg.WHATSAPP...) used by the templates, now read from the admin settings."""
    def __getattr__(self, k):
        s = S()
        return {"BRAND": s.get("brand"), "TAGLINE": s.get("tagline"), "CURRENCY": s.get("currency"),
                "WHATSAPP": wa_number(), "EMAIL": s.get("email"), "ADDRESS": s.get("address"),
                "PHONE": s.get("phone")}.get(k, "")


def products():
    if "products" not in g:
        g.products = store.products(db())
    return g.products


def by_slug(slug):
    return next((p for p in products() if p["slug"] == slug), None)


def methods():
    """The ways to pay the customer can choose right now: cash on delivery and bank transfer."""
    s = S()
    m = []
    if s.get("pay_cod") == "1":
        m.append("cod")
    if s.get("pay_bank") == "1" and (s.get("bank_account") or s.get("bank_iban")):
        m.append("bank")
    return m


def base_url():
    """https://your-domain with no slash at the end: the website address from Settings, or the address the
    visitor used (so links, the sitemap and Google's tags are right before and after the domain is bought)."""
    return (S().get("site_url") or "").strip().rstrip("/") or request.url_root.rstrip("/")


def site_url(endpoint, **kw):
    """Full link for e-mails, the sitemap and search engines."""
    return base_url() + url_for(endpoint, **kw)


def abs_url(path):
    if not path:
        return ""
    return path if path.startswith(("http://", "https://")) else base_url() + path


def client_ip():
    # ProxyFix has already put the visitor's address (as seen by the host's own proxy) in remote_addr
    return request.remote_addr or ""


# ---------------------------------------------------------------- templates

@app.template_filter("money")
def money(v):
    return money_str(v)


@app.template_filter("nm")
def nm(a):
    """Product name with its second half in italic: Oud <em>Kinam</em>, Sandal <em>Oud</em>."""
    n2 = a.get("n2") or ""
    if not n2:
        return escape(a["name"])
    if a["name"].endswith(n2):                        # keep the name's own spacing: "Oud " + Kinam
        head = a["name"][: len(a["name"]) - len(n2)]
    else:
        head = a["n1"] + (" " if n2[:1].isupper() and not a["n1"].endswith(" ") else "")
    return Markup(f'{escape(head)}<em>{escape(n2)}</em>')


@app.template_global()
def emblem(p):
    """The product's own logo (the one on its bottle label), or nothing for products added later."""
    a = catalog.by_film(p.get("film_dir") or "")
    return url_for("static", filename=f"img/logo/{a['slug']}.svg") if a else ""


@app.template_filter("no2")
def no2(n):
    return f"{int(n):02d}"


def _mtime(filename):
    try:
        return os.path.getmtime(os.path.join(app.static_folder, filename))
    except OSError:
        return 0


@functools.lru_cache(maxsize=64)
def _stamp(filename, mtime):
    try:
        with open(os.path.join(app.static_folder, filename), "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:10]
    except OSError:                                             # online the CDN holds these files, not this code:
        return (os.environ.get("VERCEL_GIT_COMMIT_SHA") or os.environ.get("VERCEL_DEPLOYMENT_ID") or "0")[-10:]


@app.template_global()
def asset(filename):
    """Static file address with a stamp of its contents, so browsers can keep a script or stylesheet for good and
    still get the new one the moment it changes."""
    return url_for("static", filename=filename, v=_stamp(filename, _mtime(filename)))


@app.template_global()
def img(path):
    """A picture's address: uploads kept in Vercel Blob are stored as full https addresses already."""
    if not path:
        return ""
    return path if path.startswith("https://") else url_for("static", filename=path)


@app.template_global()
def page_html(body):
    """Policy page text: '## ' lines become headings, blank lines separate paragraphs."""
    out, s = [], S()
    for block in re.split(r"\n\s*\n", (body or "").strip()):
        block = block.strip()
        if not block:
            continue
        if block.startswith("## "):
            head, _, rest = block.partition("\n")
            out.append(f"<h2>{escape(head[3:].strip())}</h2>")
            block = rest.strip()
            if not block:
                continue
        if block == "{pricelist}":
            out.append('<table class="plist">' + "".join(
                f"<tr><th>{escape(n)}</th><td>{escape(z)}</td><td>{escape(r)}</td><td>{escape(d)}</td></tr>" for n, z, r, d in price_lines()) + "</table>")
            continue
        html = str(rich(block.replace("{brand}", s.get("brand", ""))))
        html = re.sub(r"\[([^\]\n]+)\]\((/[\w/#-]*)\)", r'<a href="\2">\1</a>', html)      # links to this site's own pages
        em = escape(s.get("email", ""))
        html = html.replace("{email}", f'<a href="mailto:{em}">{em}</a>').replace("\n", "<br>")
        out.append(f"<p>{html}</p>")
    return Markup("\n".join(out))


@app.template_global()
def courier():
    """The delivery company shown at checkout (Settings > Delivery): its name and its logo. The logo is the one
    uploaded in Settings, or else a file named daewoo-fastex-logo.png (or .webp / .jpg) put in public/static/img/."""
    s = S()
    logo = s.get("courier_logo") or ""
    if not logo:
        logo = next((f"img/{n}" for n in COURIER_LOGO_FILES
                     if os.path.isfile(os.path.join(app.static_folder, "img", n))), "")
    return dict(name=(s.get("courier_name") or "").strip(), logo=img(logo))


COURIER_LOGO_FILES = ("daewoo-fastex-logo.png", "daewoo-fastex-logo.webp", "daewoo-fastex-logo.jpg")


@app.template_filter("brandmark")
def brandmark(name):
    """The store name with its last word in gold italic: Royale<em>Ouds</em> (a one-word name stays as it is)."""
    name = name or ""
    m = re.match(r"^(.*[a-z])([A-Z][a-z]+)$", name) or re.match(r"^(.+ )(\S+)$", name)
    if not m:
        return escape(name)
    return Markup(f"{escape(m.group(1))}<em>{escape(m.group(2))}</em>")


@app.template_global()
def csp_nonce():
    if "nonce" not in g:
        g.nonce = secrets.token_urlsafe(16)
    return g.nonce


@app.template_filter("jsonld")
def jsonld(data):
    """Structured data for Google as a <script type="application/ld+json"> block, safe against </script> in text."""
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    raw = raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return Markup(f'<script type="application/ld+json" nonce="{csp_nonce()}">{raw}</script>')


@app.context_processor
def inject():
    cart = session.get("cart") or {}
    try:
        count = sum(int(q) for q in cart.values())
    except (TypeError, ValueError, AttributeError):
        count = 0
    return dict(cfg=Cfg(), attars=products(), t=t, tr=tr, s=S(), wa=wa, wa_local=wa_local, bag_count=count,
                pay_methods=methods(), year=datetime.now().year, abs_url=abs_url, base_url=base_url,
                canonical=base_url() + request.path, org_ld=org_ld, GUIDES=guides.GUIDES)


@app.before_request
def limits():
    # public forms are tiny; only the admin panel accepts large uploads
    most = 4 * 1024 * 1024 if request.path == "/api/review" else 256 * 1024        # a review may carry three photos
    if request.content_length and request.content_length > most and not request.path.startswith("/admin"):
        abort(413)
    # the old card-payment addresses are gone for good
    if request.path.startswith("/pay/"):
        abort(410)


PRIVATE = ("/admin", "/api", "/order", "/checkout")


@app.after_request
def headers(r):
    if request.path.startswith("/static/"):
        r.headers["Cache-Control"] = "public, max-age=31536000, immutable" if ("/frames" in request.path or "/fonts" in request.path or request.args.get("v")) else "public, max-age=86400"
    else:
        r.headers.setdefault("Cache-Control", "no-store" if request.path.startswith(PRIVATE) else "no-cache")
    if request.path.startswith(PRIVATE) or r.status_code >= 400:
        r.headers["X-Robots-Tag"] = "noindex, nofollow"
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    r.headers["X-Frame-Options"] = "DENY" if request.path.startswith("/admin") else "SAMEORIGIN"
    r.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()"
    r.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    if request.is_secure:
        r.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if r.mimetype == "text/html":
        # Only this site's own scripts may run (plus inline blocks carrying this request's nonce), so injected
        # script cannot run even if some text ever slipped through. WhatsApp links are ordinary links.
        r.headers["Content-Security-Policy"] = (
            f"default-src 'self'; script-src 'self' 'nonce-{csp_nonce()}'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob: https://*.public.blob.vercel-storage.com; font-src 'self'; connect-src 'self'; media-src 'self'; object-src 'none'; "
            "base-uri 'self'; form-action 'self'; frame-ancestors " + ("'none'" if request.path.startswith("/admin") else "'self'"))
    return r


FILMS_VERSION = "1"              # raise this when a film in public/films/ is replaced, so phones fetch the new one


def film_data(folder, upright=False):
    """What the scroll-film engine needs to find a film's frames."""
    return dict(base=url_for("static", filename=f"frames/{folder}"), video=f"/films/{folder}", v=FILMS_VERSION, n=240, pn=120, ar=(9 / 16 if upright else 16 / 9))


# ---------------------------------------------------------------- what Google reads (structured data)

def org_ld():
    s = S()
    same = [s.get(k).strip() for k in ("instagram", "facebook", "tiktok", "youtube") if (s.get(k) or "").strip().startswith("https://")]
    logo = abs_url(url_for("static", filename="img/icon-512.png"))
    photo = abs_url(url_for("static", filename="img/share.jpg"))
    store_ = {"@type": ["Store", "OnlineStore"], "@id": base_url() + "/#store", "name": s.get("brand"),
              "description": t("meta.description"), "url": base_url() + "/", "image": photo, "logo": logo, "slogan": t("pure.badge"), "priceRange": _range(),
              "telephone": "+" + wa_number() if wa_number() else None, "email": s.get("email") or None,
              "currenciesAccepted": "PKR", "paymentAccepted": "Cash on delivery, Bank transfer",
              "areaServed": {"@type": "Country", "name": "Pakistan"},
              "address": {"@type": "PostalAddress", "addressCountry": "PK"},
              "sameAs": same or None}
    site = {"@type": "WebSite", "@id": base_url() + "/#website", "url": base_url() + "/", "name": s.get("brand"),
            "inLanguage": "en-PK", "publisher": {"@id": base_url() + "/#store"}}
    return {"@context": "https://schema.org", "@graph": [_clean(store_), site]}


def _range():
    ps = [p["price"] for p in products()]
    return f"{money_str(min(ps))} - {money_str(max(ps))}" if ps else None


def _clean(d):
    return {k: v for k, v in d.items() if v not in (None, "", [])}


def product_ld(a, reviews=()):
    shown = [v for v in a["variants"]] or a["all_variants"]
    offers = []
    for v in shown:
        offers.append(_clean({"@type": "Offer", "price": str(v["price"]), "priceCurrency": "PKR",
                              "name": f'{a["name"]} {v["label"]}', "sku": f'{a["slug"]}-{v["id"]}',
                              "availability": "https://schema.org/OutOfStock" if v["sold_out"] else "https://schema.org/InStock",
                              "itemCondition": "https://schema.org/NewCondition", "url": site_url("attar", slug=a["slug"]),
                              "seller": {"@id": base_url() + "/#store"},
                              "shippingDetails": {"@type": "OfferShippingDetails",
                                                  "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "PK"},
                                                  "shippingRate": {"@type": "MonetaryAmount", "currency": "PKR",
                                                                   "value": str(store.delivery_for(S(), v["price"]))},
                                                  "deliveryTime": {"@type": "ShippingDeliveryTime",
                                                                   "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 2, "unitCode": "DAY"},
                                                                   "transitTime": {"@type": "QuantitativeValue", "minValue": 2, "maxValue": 5, "unitCode": "DAY"}}},
                              "hasMerchantReturnPolicy": {"@type": "MerchantReturnPolicy", "applicableCountry": "PK",
                                                          "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
                                                          "merchantReturnDays": 7, "returnMethod": "https://schema.org/ReturnByMail",
                                                          "returnFees": "https://schema.org/ReturnFeesCustomerResponsibility"}}))
    stars = store.review_stars(reviews)
    imgs = [abs_url(img(a[k])) for k in ("img_card", "img_wide") if a.get(k)]
    prod = _clean({"@type": "Product", "@id": site_url("attar", slug=a["slug"]) + "#product", "name": a["name"],
                   "description": a.get("seo_description") or a["line"] or a["story"][:300],
                   "image": list(dict.fromkeys(imgs)), "sku": a["slug"], "category": "Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne",
                   "brand": {"@type": "Brand", "name": S().get("brand")},
                   "additionalProperty": [{"@type": "PropertyValue", "name": n, "value": a[k]}
                                          for n, k in (("Type", "kind"), ("Top notes", "top"), ("Heart", "heart"), ("Base notes", "base")) if a.get(k)]
                   + [{"@type": "PropertyValue", "name": "Extraction", "value": "Water distillation"}, {"@type": "PropertyValue", "name": "Chemical additions", "value": "0%"}],
                   "aggregateRating": {"@type": "AggregateRating", "ratingValue": stars[0], "reviewCount": stars[1], "bestRating": 5, "worstRating": 1} if stars else None,
                   "review": [_clean({"@type": "Review", "author": {"@type": "Person", "name": r["name"]}, "reviewBody": r["body"],
                                      "datePublished": datetime.fromtimestamp(r["created"], timezone.utc).strftime("%Y-%m-%d"),
                                      "reviewRating": {"@type": "Rating", "ratingValue": r["rating"], "bestRating": 5, "worstRating": 1}})
                              for r in reviews if r["rating"]][:10],
                   "offers": offers[0] if len(offers) == 1 else {"@type": "AggregateOffer", "priceCurrency": "PKR",
                                                                 "lowPrice": str(min(int(o["price"]) for o in offers)),
                                                                 "highPrice": str(max(int(o["price"]) for o in offers)),
                                                                 "offerCount": len(offers), "offers": offers} if offers else None})
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": base_url() + "/"},
        {"@type": "ListItem", "position": 2, "name": t("nav.shop"), "item": site_url("shop")},
        {"@type": "ListItem", "position": 3, "name": a["name"], "item": site_url("attar", slug=a["slug"])}]}
    graph = [prod, crumbs]
    if a["film"]:
        f = film_data(a["film_dir"])
        graph.append({"@type": "VideoObject", "name": f'{a["name"]}: the film', "description": a["line"] or a["name"],
                      "thumbnailUrl": [abs_url(img(a["img_card"]))], "uploadDate": "2026-12-26T12:00:00+05:00", "duration": "PT10S",
                      "contentUrl": abs_url(f'{f["video"]}-w.mp4?v={f["v"]}')})
    return {"@context": "https://schema.org", "@graph": graph}


def faq_items():
    out = []
    for i in range(1, 13):
        q, ans = t(f"faq.q{i}").strip(), t(f"faq.a{i}").strip()
        if q and ans and not q.startswith("faq."):
            out.append((q, ans))
    return out


def faq_ld(items):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def crumbs_ld(*items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate((("Home", base_url() + "/"), *items))]}


def list_ld(ps=None, name=None):
    return {"@context": "https://schema.org", "@type": "ItemList", "name": name or t("seo.shop_title"),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": site_url("attar", slug=p["slug"]), "name": p["name"]}
                                for i, p in enumerate(products() if ps is None else ps)]}


# ---------------------------------------------------------------- pages

@app.get("/")
def home():
    by_film = {p["film_dir"]: p for p in products()}
    scenes = []
    for i, (a, b) in enumerate(catalog.HOUSE_SCENES):
        p = by_film.get(catalog.ATTARS[i]["film"]) if i < len(catalog.ATTARS) else None
        if p:
            scenes.append(dict(a=a, b=b, va=catalog.HOUSE_VIDEO[i][0], vb=catalog.HOUSE_VIDEO[i][1], p=p, last=(i == len(catalog.HOUSE_SCENES) - 1)))
    faq = faq_items()
    return render_template("index.html", house=film_data("house"), scenes=scenes, video_end=catalog.HOUSE_VIDEO_END, craft=store.craft(S()),
                           count=f"{len(products()):02d}", faq=faq, faq_ld=faq_ld(faq) if faq else None, list_ld=list_ld())


@app.get("/film")
def house_film():
    return redirect(url_for("home"), 301)


@app.get("/attar/<slug>")
def attar(slug):
    a = by_slug(slug)
    if not a:
        new = store.redirect_for(db(), slug)              # the product's address was changed: send old links on
        if new and new != slug:
            return redirect(url_for("attar", slug=new), 301)
        abort(404)
    ps = products()
    i = ps.index(a)
    nxt, prv = ps[(i + 1) % len(ps)], ps[(i - 1) % len(ps)]
    reviews = store.reviews(db(), a["id"], status="approved")
    faq = (catalog.by_film(a["film_dir"]) or {}).get("faq") or []
    return render_template("attar.html", a=a, faq=faq, faq_ld=faq_ld(faq) if faq else None, stars=store.review_stars(reviews), film=film_data(a["film_dir"], a["upright"]) if a["film"] else None,
                           nxt=nxt, prv=prv, ld=product_ld(a, reviews), reviews=reviews)


@app.get("/films/<path:name>")
def film_file(name):
    """The films phones play. Online, Vercel's CDN answers these addresses itself; this is for your own computer."""
    return send_from_directory(os.path.join(store.HERE, "public", "films"), name, conditional=True, max_age=0)


@app.get("/shop")
def shop():
    return render_template("shop.html", ps=products(), page="shop", list_ld=list_ld())


@app.get("/oud")
@app.get("/attar")
def family():
    """Two landing pages for the two things people search for: the oud oils, and the other attars."""
    page = request.path.strip("/")
    ps = [p for p in products() if ("oud" in (p["name"] + " " + p["kind"]).lower()) == (page == "oud")]
    return render_template("shop.html", ps=ps, page=page, list_ld=list_ld(ps, t(f"seo.{page}_title")))


def guide(key):
    g_ = guides.BY_KEY.get(key)
    if not g_:
        return None
    s = S()
    return dict(g_, title=s.get(f"page.{key}.title") or g_["title"], body=s.get(f"page.{key}.body") or g_["body"])


@app.get("/guides")
def guides_index():
    gs = [guide(x["key"]) for x in guides.GUIDES]
    return render_template("guides.html", guides=gs, crumbs=crumbs_ld((t("guides.label"), site_url("guides_index"))))


@app.get("/guides/<key>")
def guide_page(key):
    gd = guide(key) or abort(404)
    ps = [p for k in gd["products"] for p in products() if p["slug"] == k]
    url = site_url("guide_page", key=key)
    art = {"@context": "https://schema.org", "@type": "Article", "headline": gd["title"], "description": gd["desc"], "mainEntityOfPage": url,
           "inLanguage": "en-PK", "datePublished": "2027-01-02", "dateModified": "2027-01-02", "image": abs_url(url_for("static", filename="img/share.jpg")),
           "author": {"@id": base_url() + "/#store"}, "publisher": {"@id": base_url() + "/#store"}}
    return render_template("guide.html", g=gd, ps=ps, art=art, faq_ld=faq_ld(gd["faq"]),
                           crumbs=crumbs_ld((t("guides.label"), site_url("guides_index")), (gd["title"], url)),
                           others=[guide(x["key"]) for x in guides.GUIDES if x["key"] != key])


# ---------------------------------------------------------------- for search engines

@app.get("/robots.txt")
def robots():
    body = ("User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/\nDisallow: /checkout\nDisallow: /order/\n\n"
            f"Sitemap: {site_url('sitemap')}\n")
    return app.response_class(body, mimetype="text/plain")


@app.get("/favicon.ico")
def favicon():
    if os.path.isfile(os.path.join(app.static_folder, "favicon.ico")):
        return app.send_static_file("favicon.ico")
    return redirect("/static/favicon.ico", 308)                 # online the CDN holds it


@app.get("/site.webmanifest")
def manifest():
    s = S()
    return jsonify(name=s.get("brand"), short_name=s.get("brand"), description=t("meta.description"),
                   start_url="/", display="standalone", background_color="#0b0806", theme_color="#0b0806",
                   icons=[{"src": url_for("static", filename="img/icon-192.png"), "sizes": "192x192", "type": "image/png"},
                          {"src": url_for("static", filename="img/icon-512.png"), "sizes": "512x512", "type": "image/png"}])


@app.get("/sitemap.xml")
def sitemap():
    def u(loc, lastmod=None, pri="0.5", images=()):
        im = "".join(f"<image:image><image:loc>{escape(x)}</image:loc></image:image>" for x in images if x)
        lm = f"<lastmod>{datetime.fromtimestamp(lastmod, timezone.utc).strftime('%Y-%m-%d')}</lastmod>" if lastmod else ""
        return f"<url><loc>{escape(loc)}</loc>{lm}<priority>{pri}</priority>{im}</url>"
    ps = products()
    newest = max([p.get("updated") or 0 for p in ps] or [0]) or None
    rows = [u(base_url() + "/", newest, "1.0"), u(site_url("shop"), newest, "0.9"), u(base_url() + "/oud", newest, "0.9"), u(base_url() + "/attar", newest, "0.9")]
    for p in ps:
        rows.append(u(site_url("attar", slug=p["slug"]), p.get("updated"), "0.8",
                      [abs_url(img(p["img_card"])), abs_url(img(p["img_wide"]))]))
    rows += [u(site_url("guides_index"), None, "0.7")] + [u(site_url("guide_page", key=x["key"]), None, "0.7") for x in guides.GUIDES]
    rows += [u(site_url(e), None, "0.3") for e in ("delivery", "terms", "privacy")]
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">' + "".join(rows) + "</urlset>")
    return app.response_class(xml, mimetype="application/xml")


@app.get("/terms")
def terms():
    return render_template("legal.html", kind="terms", page=store.page(S(), "terms"))


@app.get("/privacy")
def privacy():
    return render_template("legal.html", kind="privacy", page=store.page(S(), "privacy"))


@app.get("/delivery")
def delivery():
    return render_template("legal.html", kind="delivery", page=store.page(S(), "delivery"))


# ---------------------------------------------------------------- viewing requests

_hits = defaultdict(list)


def rate_limited(bucket, limit, window=3600, key_extra=""):
    key = (bucket, client_ip() if not key_extra else key_extra)
    now = time.time()
    if len(_hits) > 20000:                                   # forget old visitors so memory stays small
        for k in [k for k, v in _hits.items() if not v or now - v[-1] > 86400]:
            _hits.pop(k, None)
    _hits[key] = [x for x in _hits[key] if now - x < window]
    if len(_hits[key]) >= limit:
        return True
    _hits[key].append(now)
    return False


PHONE = re.compile(r"[+\d][\d\s\-()]{6,}")
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


@app.post("/api/enquiry")
def enquiry():
    d = request.get_json(silent=True) or request.form
    if d.get("website"):                      # honeypot
        return jsonify(ok=True)
    name = (d.get("name") or "").strip()[:120]
    phone = (d.get("phone") or "").strip()[:40]
    email = (d.get("email") or "").strip()[:160]
    attar = (d.get("attar") or "").strip()[:60]
    msg = (d.get("message") or "").strip()[:1500]
    errors = {}
    if len(name) < 2: errors["name"] = "Please tell us your name."
    if not PHONE.fullmatch(phone): errors["phone"] = "Enter a phone or WhatsApp number we can reach you on."
    if email and not EMAIL.fullmatch(email): errors["email"] = "That email address looks incomplete."
    if errors:
        return jsonify(ok=False, errors=errors), 422
    if rate_limited("enquiry", 5):
        return jsonify(ok=False, error="Too many requests. Please try again in an hour or message us on WhatsApp."), 429
    db().execute("INSERT INTO enquiries(created,name,phone,email,attar,message,ip) VALUES(?,?,?,?,?,?,?)",
                 (time.time(), name, phone, email, attar, msg, client_ip()))
    s = S()
    if notify.ready(s):
        notify.send(s, (s.get("notify_email") or s.get("email") or "").strip(), f"Viewing request from {name}",
                    f"Name: {name}\nPhone: {phone}\nEmail: {email}\nAttar: {attar or 'a selection'}\n\n{msg}\n\n"
                    f"{site_url('admin.enquiries')}\n")
    return jsonify(ok=True)


# ---------------------------------------------------------------- customer reviews

LINK = re.compile(r"https?:|www\.|\b[\w-]+\.(?:com|net|org|pk|info|xyz|biz)\b", re.I)


@app.template_filter("day")
def day(ts):
    """A date as people in Pakistan would see it: 26 December 2026."""
    d = datetime.fromtimestamp(ts, timezone(timedelta(hours=5)))
    return f"{d.day} {d:%B %Y}"


@app.post("/api/review")
def api_review():
    json_only()
    d = request.get_json(silent=True)
    d = d if isinstance(d, dict) else {}
    if d.get("website"):                      # honeypot
        return jsonify(ok=False, error=t("rev.error")), 422
    a = by_slug(str(d.get("product") or ""))
    if not a:
        return jsonify(ok=False, error=t("rev.error")), 404
    name, body = store.clean_review(str(d.get("name") or ""), str(d.get("review") or ""))
    errors = {}
    if len(name) < 2: errors["name"] = "Please enter your name."
    elif len(name) > store.REVIEW_NAME: errors["name"] = f"Please keep your name under {store.REVIEW_NAME} characters."
    elif LINK.search(name): errors["name"] = "Please leave links out."
    if len(body) < 3: errors["review"] = "Please write a few words."
    elif len(body) > store.REVIEW_BODY: errors["review"] = f"Please keep it under {store.REVIEW_BODY} characters."
    elif LINK.search(body): errors["review"] = "Please leave links out."
    rating = d.get("rating")
    rating = int(rating) if str(rating) in ("1", "2", "3", "4", "5") else None
    if not rating: errors["rating"] = "Please choose from 1 to 5 stars."
    photos, sent = [], d.get("photos") or []
    if not isinstance(sent, list) or len(sent) > store.REVIEW_PHOTOS:
        errors["photos"] = f"Please add up to {store.REVIEW_PHOTOS} photos."
    if errors:
        return jsonify(ok=False, errors=errors), 422
    if rate_limited("review", 12):
        return jsonify(ok=False, error="Too many reviews from this connection. Please try again in an hour."), 429
    try:
        for x in sent:                        # each photo comes as base64, already made small by the page
            photos.append(media.review_photo(base64.b64decode(str(x).split(",", 1)[-1], validate=True)))
    except (ValueError, binascii.Error):
        return jsonify(ok=False, errors={"photos": "One of the photos could not be read. Please use JPG, PNG or WebP."}), 422
    con, now, ip = db(), time.time(), client_ip()
    with store.tx(con):                       # counted in the database, so the limit holds however many copies of the site run
        if con.execute("SELECT 1 FROM reviews WHERE product_id=? AND name=? AND body=?", (a["id"], name, body)).fetchone():
            return jsonify(ok=False, error="We already have this review. Thank you."), 409
        if con.execute("SELECT COUNT(*) FROM reviews WHERE ip=? AND created>?", (ip, now - 3600)).fetchone()[0] >= 5:
            return jsonify(ok=False, error="Too many reviews from this connection. Please try again in an hour."), 429
        con.execute("INSERT INTO reviews(product_id,created,name,body,ip,status,rating) VALUES(?,?,?,?,?,'pending',?)", (a["id"], now, name, body, ip, rating))
        rid = con.execute("SELECT MAX(id) FROM reviews WHERE ip=? AND created=?", (ip, now)).fetchone()[0]
    saved = []
    for data in photos:                       # the words are kept even if the picture store does not answer
        try:
            saved.append(media.save(f"review-{rid}-{secrets.token_hex(8)}.webp", data))
        except ValueError:
            log.warning("review %s: a photo could not be stored", rid)
    if saved:
        con.execute("UPDATE reviews SET images=? WHERE id=?", (json.dumps(saved), rid))
    s = S()
    if notify.ready(s):
        notify.send(s, (s.get("notify_email") or s.get("email") or "").strip(), f"New review of {a['name']} waiting for approval",
                    f"{name} ({rating} of 5 stars, {len(saved)} photos)\n\n{body}\n\nApprove or reject it: {site_url('admin.reviews')}\n")
    return jsonify(ok=True)


# ---------------------------------------------------------------- the bag

def cart_payload():
    lines, clean = store.cart_lines(db(), session.get("cart") or {})
    if clean != (session.get("cart") or {}):
        session["cart"] = clean
    s = S()
    subtotal = sum(x["line_total"] for x in lines)
    deliv = store.delivery_for(s, subtotal)
    free_over = store._int(s.get("free_over"))
    for x in lines:
        x["img"] = img(x["img"])
        x["url"] = url_for("attar", slug=x["slug"])
        x["price_str"] = money_str(x["price"])
        x["line_str"] = money_str(x["line_total"])
    return dict(ok=True, lines=lines, count=sum(x["qty"] for x in lines), subtotal=subtotal,
                subtotal_str=money_str(subtotal), delivery=deliv,
                delivery_str=money_str(deliv) if deliv else t("bag.free"),
                total=subtotal + deliv, total_str=money_str(subtotal + deliv),
                free_note=t("bag.free_over", amount=money_str(free_over)) if free_over and deliv else "")


def json_only():
    # The bag and checkout only accept JSON sent by our own pages. Browsers cannot send JSON to another site
    # without its permission, so this also stops other sites from filling someone's bag or placing orders.
    if not request.is_json:
        abort(415)
    return request.get_json(silent=True) or {}


@app.get("/api/cart")
def api_cart():
    return jsonify(cart_payload())


@app.post("/api/cart")
def api_cart_change():
    d = json_only()
    try:
        vid, qty = int(d.get("variant_id")), int(d.get("qty", 1))
    except (TypeError, ValueError):
        return jsonify(ok=False, error="Choose a size first."), 400
    v = store.variant(db(), vid)
    if not v or not v["buyable"]:
        return jsonify(ok=False, error="This size is no longer available."), 404
    cart = dict(session.get("cart") or {})
    key = str(vid)
    have = int(cart.get(key, 0))
    want = have + qty if d.get("mode") == "add" else qty
    want = max(0, min(want, 20))
    msg = None
    if v["stock"] is not None and want > v["stock"]:
        want = v["stock"]
        msg = t("buy.sold_out") if want <= 0 else t("buy.low", n=v["stock"])
    if want <= 0:
        cart.pop(key, None)
    else:
        cart[key] = want
    session["cart"] = cart
    session.permanent = True
    p = cart_payload()
    if msg:
        p["notice"] = msg
    return jsonify(p)


# ---------------------------------------------------------------- checkout

@app.get("/checkout")
def checkout():
    p = cart_payload()
    if not p["lines"]:
        return redirect(url_for("shop"))
    s = S()
    cod_max = store._int(s.get("cod_max"))
    cod_blocked = bool(cod_max and p["total"] > cod_max)
    usable = [m for m in methods() if not (m == "cod" and cod_blocked)]
    return render_template("checkout.html", bag=p, cod_blocked=cod_blocked, cod_max=money_str(cod_max),
                           default_method=usable[0] if usable else "")


@app.post("/api/checkout")
def api_checkout():
    d = json_only()
    if d.get("website"):
        return jsonify(ok=False, error="Please try again."), 400
    s = S()
    c = {k: (d.get(k) or "").strip() for k in ("name", "phone", "email", "city", "address", "notes")}
    c["name"], c["phone"], c["email"] = c["name"][:120], c["phone"][:40], c["email"][:160]
    c["city"], c["address"], c["notes"] = c["city"][:80], c["address"][:400], c["notes"][:600]
    method = d.get("method") or ""
    errors = {}
    if len(c["name"]) < 2: errors["name"] = "Please enter your full name."
    if not PHONE.fullmatch(c["phone"]) or len(re.sub(r"\D", "", c["phone"])) < 10:
        errors["phone"] = "Enter a phone number we can call, such as 0300 1234567."
    if c["email"] and not EMAIL.fullmatch(c["email"]): errors["email"] = "That email address looks incomplete."
    if len(c["city"]) < 2: errors["city"] = "Which city should we deliver to?"
    if len(c["address"]) < 8: errors["address"] = "Please write the full address: house, street and area."
    avail = methods()
    if method not in avail:
        errors["method"] = "Choose how you would like to pay."
    if errors:
        return jsonify(ok=False, errors=errors), 422

    raw = session.get("cart") or {}
    lines, clean = store.cart_lines(db(), raw)
    try:
        changed = clean != {str(k): int(v) for k, v in raw.items()}
    except (TypeError, ValueError):
        changed = True
    if changed and raw:
        session["cart"] = clean
        return jsonify(ok=False, error="Sorry, something in your bag has just sold out or changed. Your bag has been updated; please check it and order again."), 409
    if not lines:
        return jsonify(ok=False, error="Your bag is empty. It may have expired; please add the oud again."), 400
    subtotal = sum(x["line_total"] for x in lines)
    total = subtotal + store.delivery_for(s, subtotal)
    cod_max = store._int(s.get("cod_max"))
    if method == "cod" and cod_max and total > cod_max:
        return jsonify(ok=False, errors={"method": t("co.cod_limit", amount=money_str(cod_max))}), 422
    if rate_limited("order", 10):
        return jsonify(ok=False, error="Too many orders from this connection. Please message us on WhatsApp."), 429

    try:
        o = store.create_order(db(), s, lines, c, method, client_ip())
    except store.OutOfStock as e:
        return jsonify(ok=False, error=f"Sorry, {e.name} has just sold out. Your bag has been updated."), 409

    session["cart"] = {}
    notify.new_order(s, o, store.METHODS, site_url("admin.order", oid=o["id"]), order_link(o))
    return jsonify(ok=True, redirect=url_for("order_page", number=o["number"], token=o["token"]))


def order_link(o):
    return site_url("order_page", number=o["number"], token=o["token"])


def get_order(number, token):
    if len(number) > 40 or len(token) > 80:
        abort(404)
    o = store.order(db(), number=number)
    if not o or not secrets.compare_digest(o["token"].encode(), token.encode()):
        abort(404)
    return o


@app.get("/order/<number>/<token>")
def order_page(number, token):
    o = get_order(number, token)
    return render_template("order.html", o=o,
                           status_label=store.label(store.ORDER_STATUSES, o["status"]),
                           payment_label=store.label(store.PAYMENT_STATUSES, o["payment"]),
                           method_label=t("co." + o["method"]) if o["method"] in ("cod", "bank") else store.method_label(o["method"]))


# ---------------------------------------------------------------- errors

@app.errorhandler(404)
@app.errorhandler(410)
def nf(e):
    if request.path.startswith("/api/"):
        return jsonify(ok=False, error="Not found."), e.code
    return render_template("legal.html", kind="404", page=("That page is not here.", "")), e.code


@app.errorhandler(400)
@app.errorhandler(405)
@app.errorhandler(415)
def bad(e):
    if request.path.startswith("/api/") or request.is_json:
        return jsonify(ok=False, error="That request could not be understood. Please reload the page."), e.code
    return render_template("legal.html", kind="404", page=("That did not work.", "Please go back and try again.")), e.code


@app.errorhandler(413)
def too_big(_):
    if request.path.startswith("/admin"):
        return "That file is too large. Photos must be under 25 MB.", 413
    return jsonify(ok=False, error="That is too much to send at once. Please use fewer or smaller photos."), 413


@app.errorhandler(500)
def broken(e):
    log.exception("server error on %s", request.path)
    if request.path.startswith("/api/"):
        return jsonify(ok=False, error="Something went wrong on our side. Please try again, or message us on WhatsApp."), 500
    try:
        return render_template("legal.html", kind="404", page=("Something went wrong.", "Please try again in a minute, or message us on WhatsApp.")), 500
    except Exception:
        return "Something went wrong. Please try again in a minute.", 500


import admin  # noqa: E402  (the admin panel uses the helpers above)
app.register_blueprint(admin.bp)

if __name__ == "__main__":
    # python app.py is for trying the site on this computer over plain http, so login cookies may go over http here.
    # On the live site (wsgi.py) they are https-only.
    app.config["SESSION_COOKIE_SECURE"] = os.environ.get("ROYALOUDS_SECURE_COOKIES") == "1"
    app.run(host="127.0.0.1" if os.environ.get("ROYALOUDS_PUBLIC") != "1" else "0.0.0.0",
            debug=os.environ.get("ROYALOUDS_DEBUG") == "1", port=int(os.environ.get("PORT", 5000)))
