"""Order e-mails. Optional: they are sent only when an e-mail server is filled in under Settings.

Sending happens in the background, so a slow mail server never slows down the customer's checkout.
"""
import smtplib, ssl, threading, logging
from email.message import EmailMessage
from email.utils import formataddr

log = logging.getLogger("royalouds.mail")


def ready(s):
    return bool((s.get("smtp_host") or "").strip())


def _send(s, to, subject, body):
    msg = EmailMessage()
    sender = (s.get("smtp_from") or s.get("smtp_user") or s.get("email") or "").strip()
    msg["From"] = formataddr((s.get("brand") or "Shop", sender))
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    host, port = s["smtp_host"].strip(), int(s.get("smtp_port") or 587)
    user, pw = (s.get("smtp_user") or "").strip(), s.get("smtp_password") or ""
    ctx = ssl.create_default_context()
    if s.get("smtp_ssl") == "1" or port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=20, context=ctx)
    else:
        server = smtplib.SMTP(host, port, timeout=20)
        server.ehlo()
        if server.has_extn("starttls"):
            server.starttls(context=ctx)
            server.ehlo()
    try:
        if user:
            server.login(user, pw)
        server.send_message(msg)
    finally:
        try:
            server.quit()
        except Exception:
            pass


def send(s, to, subject, body, wait=False):
    """Sends one e-mail. Returns None, or the error text when wait=True and it failed."""
    if not ready(s) or not to:
        return "No e-mail server is set up." if wait else None
    s = dict(s)

    def run():
        try:
            _send(s, to, subject, body)
        except Exception as e:                       # never let e-mail problems break the shop
            log.warning("e-mail to %s failed: %s", to, e)
            return str(e)
        return None
    if wait:
        return run()
    threading.Thread(target=run, daemon=True).start()
    return None


def money(s, v):
    return f"{s.get('currency') or 'Rs'} {int(v):,}"


def order_text(s, o, methods):
    lines = [f"Order {o['number']}", ""]
    for it in o["items"]:
        lines.append(f"  {it['qty']} x {it['name']} ({it['size']})   {money(s, it['line_total'])}")
    lines += ["", f"Subtotal: {money(s, o['subtotal'])}",
              f"Delivery: {money(s, o['delivery']) if o['delivery'] else 'Free'}",
              f"Total: {money(s, o['total'])}",
              f"Payment: {methods.get(o['method'], o['method'])}",
              f"Delivery by: {s.get('courier_name') or 'Daewoo Fastex'}", "",
              "Delivering to:", f"  {o['name']}", f"  {o['phone']}"]
    if o.get("email"):
        lines.append(f"  {o['email']}")
    lines += [f"  {o['address']}", f"  {o['city']}"]
    if o.get("notes"):
        lines += ["", f"Notes: {o['notes']}"]
    return "\n".join(lines)


def new_order(s, o, methods, admin_link, customer_link):
    """E-mails the shop (and the customer, if they gave an e-mail) about a new order."""
    if not ready(s):
        return
    body = order_text(s, o, methods)
    to_shop = (s.get("notify_email") or s.get("email") or "").strip()
    send(s, to_shop, f"New order: {o['number']} ({money(s, o['total'])})", f"{body}\n\nOpen it in the admin panel:\n{admin_link}\n")
    if o.get("email") and s.get("email_customers") == "1":
        intro = f"Thank you for your order, {o['name'].split(' ')[0]}.\n\n"
        courier = s.get("courier_name") or "Daewoo Fastex"
        wa = s.get("whatsapp") or ""
        if o["method"] == "bank":
            intro += (f"Please transfer {money(s, o['total'])} to:\n  {s.get('bank_title')}\n  {s.get('bank_name')}\n"
                      f"  Account {s.get('bank_account')}\n  IBAN {s.get('bank_iban')}\n"
                      f"then send the payment screenshot on WhatsApp to +{wa} with your order number {o['number']}.\n"
                      f"We send your order by {courier} as soon as the payment is confirmed.\n\n")
        elif o["method"] == "cod":
            intro += f"Your order comes by {courier}. Please keep {money(s, o['total'])} ready in cash for the courier.\n\n"
        send(s, o["email"], f"{s.get('brand')}: your order {o['number']}",
             f"{intro}{body}\n\nSee your order at any time:\n{customer_link}\n\n{s.get('brand')}\n")
