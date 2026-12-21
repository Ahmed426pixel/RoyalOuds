"""Card payments through Safepay (getsafepay.com), using its hosted checkout.

The customer types their card number on Safepay's own page, never on this site, so the site never sees or stores
card details. The flow follows Safepay's current Express Checkout (the same calls their official SDK makes):

  1. POST /order/payments/v3/          create a payment session ("tracker") for the exact order total
  2. POST /client/passport/v1/token    a short-lived token that lets the browser open that session
  3. redirect the customer to          <checkout host>/embedded/?environment=..&tracker=..&tbt=..&source=hosted
                                       &redirect_url=..&cancel_url=..
  4. Safepay sends the customer back to redirect_url?tracker=track_...
  5. GET /reporter/api/v1/payments/<tracker>   the order is marked paid only when Safepay itself reports the
                                       tracker as TRACKER_ENDED. Neither the return link nor the webhook is
                                       trusted on its own: both only trigger this check.

Every request is authenticated with the secret key in the X-SFPY-MERCHANT-SECRET header.
"""
import json, os, urllib.error, urllib.parse, urllib.request

HOSTS = {
    "sandbox": ("https://sandbox.api.getsafepay.com", "https://sandbox.api.getsafepay.com/embedded/"),
    "production": ("https://api.getsafepay.com", "https://getsafepay.com/embedded/"),
}
PAID = "TRACKER_ENDED"


class PaymentError(Exception):
    pass


def configured(s):
    return bool((s.get("safepay_public_key") or "").strip() and (s.get("safepay_secret_key") or "").strip())


def _hosts(s):
    env = "production" if s.get("safepay_env") == "production" else "sandbox"
    api, checkout = HOSTS[env]
    # for automated tests only: point the client at a local stand-in for Safepay
    api = os.environ.get("ZARIN_SAFEPAY_API", api)
    checkout = os.environ.get("ZARIN_SAFEPAY_CHECKOUT", checkout)
    return env, api, checkout


def _call(s, method, path, body=None):
    _, api, _ = _hosts(s)
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(api + path, data=data, method=method, headers={
        "Content-Type": "application/json", "Accept": "application/json",
        "X-SFPY-MERCHANT-SECRET": (s.get("safepay_secret_key") or "").strip(),
        "User-Agent": "zarin-shop/1.0",
    })
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
    except urllib.error.HTTPError as e:
        detail = e.read()[:300].decode("utf-8", "replace")
        raise PaymentError(f"Safepay answered {e.code} on {path}: {detail}")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise PaymentError(f"Could not reach Safepay ({e})")
    try:
        return json.loads(raw)
    except ValueError:
        raise PaymentError(f"Safepay sent an unexpected answer on {path}")


def start(s, order, redirect_url, cancel_url):
    """Creates the payment session and returns (tracker, checkout_url)."""
    env, _, checkout = _hosts(s)
    res = _call(s, "POST", "/order/payments/v3/", {
        "merchant_api_key": s["safepay_public_key"].strip(),
        "intent": "CYBERSOURCE",
        "mode": "payment",
        "currency": "PKR",
        "amount": int(order["total"]) * 100,              # Safepay takes the smallest unit: paisa
        "metadata": {"order_id": order["number"]},
    })
    try:
        tracker = res["data"]["tracker"]["token"]
    except (KeyError, TypeError):
        raise PaymentError("Safepay did not return a payment session. Check the API keys in Settings.")
    tok = _call(s, "POST", "/client/passport/v1/token", {})
    tbt = tok.get("data") if isinstance(tok, dict) else None
    if isinstance(tbt, dict):
        tbt = tbt.get("token")
    if not isinstance(tbt, str) or not tbt:
        raise PaymentError("Safepay did not return a checkout token. Check the secret key in Settings.")
    q = urllib.parse.urlencode({
        "environment": env, "tracker": tracker, "tbt": tbt, "source": "hosted",
        "order_id": order["number"], "redirect_url": redirect_url, "cancel_url": cancel_url,
    })
    return tracker, f"{checkout}?{q}"


def state(s, tracker):
    """The tracker's state as Safepay reports it, e.g. TRACKER_ENDED when paid."""
    res = _call(s, "GET", "/reporter/api/v1/payments/" + urllib.parse.quote(tracker, safe=""))
    d = res.get("data") if isinstance(res, dict) else None
    if isinstance(d, dict):
        t = d.get("tracker") if isinstance(d.get("tracker"), dict) else d
        st = t.get("state")
        if isinstance(st, str):
            return st
    raise PaymentError("Safepay did not report a state for this payment")


def is_paid(s, tracker):
    return state(s, tracker) == PAID


def find_tracker(payload):
    """The tracker token inside a webhook body, wherever Safepay puts it."""
    if isinstance(payload, str):
        return payload if payload.startswith("track_") else None
    if isinstance(payload, dict):
        for k in ("tracker", "token"):
            v = payload.get(k)
            if isinstance(v, str) and v.startswith("track_"):
                return v
        payload = list(payload.values())
    if isinstance(payload, list):
        for v in payload:
            t = find_tracker(v)
            if t:
                return t
    return None
