"""One confirmation email per order, sent through Brevo's web API.

A web API is used because free hosting blocks the usual email ports. Without
BREVO_API_KEY and MAIL_FROM the shop works as normal and says no email was sent.
"""
import os
from html import escape

import httpx

from .stylist import rupees

NOTE = "Bellevoix Couture is a portfolio demonstration: no payment has been taken and nothing will be shipped."


def enabled() -> bool:
    return bool(os.getenv("BREVO_API_KEY") and os.getenv("MAIL_FROM"))


def build(order: dict) -> tuple[str, str, str]:
    """Subject, plain text and HTML. Everything a customer typed is escaped."""
    lines = [(f"{i['name']}, {i['size']} × {i['quantity']}", rupees(i["unit_price"] * i["quantity"])) for i in order["items"]]
    lines.append((f"{order['delivery'].title()} delivery", rupees(order["delivery_fee"]) if order["delivery_fee"] else "Free"))
    first = order["recipient"].split()[0]
    subject = f"Thank you for shopping with us: order {order['id']}"
    text = "\n".join([f"Hello {first},", "", "Thank you for shopping with Bellevoix Couture. Your order is confirmed.", "",
                      f"Order {order['id']}", *[f"- {name}: {price}" for name, price in lines],
                      f"Total: {rupees(order['total'])}", "", f"Deliver to: {order['recipient']}, {order['address']}", "", NOTE])
    rows = "".join(f'<tr><td style="padding:10px 0;border-bottom:1px solid #8f7a3b">{escape(name)}</td>'
                   f'<td align="right" style="padding:10px 0 10px 16px;border-bottom:1px solid #8f7a3b;white-space:nowrap">{escape(price)}</td></tr>'
                   for name, price in lines)
    html = f"""<!DOCTYPE html><html><body style="margin:0;background:#2a173d;padding:24px 12px">
<table role="presentation" align="center" width="100%" style="max-width:560px;background:#3e2557;color:#f6efe2;font:16px/1.6 Arial,sans-serif;border:4px solid #8f7a3b"><tr><td style="padding:34px 28px">
<p style="margin:0;text-align:center;font:26px Georgia,serif;color:#cfa85a">BELLEVOIX<br><span style="font-size:14px">COUTURE</span></p>
<h1 style="font:28px/1.25 Georgia,serif;margin:28px 0 12px">Thank you for shopping with us, {escape(first)}</h1>
<p>Your order <b>{escape(order['id'])}</b> is confirmed.</p>
<table role="presentation" width="100%" style="color:#f6efe2;font-size:16px;border-collapse:collapse">{rows}
<tr><td style="padding:14px 0"><b>Total</b></td><td align="right" style="padding:14px 0"><b>{escape(rupees(order['total']))}</b></td></tr></table>
<p><b>Deliver to</b><br>{escape(order['recipient'])}<br>{escape(order['address'])}</p>
<p style="color:#d5c7e0;font-size:14px;margin-bottom:0">{NOTE}</p></td></tr></table></body></html>"""
    return subject, text, html


def send_confirmation(to: str, order: dict) -> bool:
    """True only if the email service accepted the message."""
    if not enabled():
        return False
    subject, text, html = build(order)
    try:
        answer = httpx.post("https://api.brevo.com/v3/smtp/email", timeout=8,
                            headers={"api-key": os.environ["BREVO_API_KEY"]},
                            json={"sender": {"name": "Bellevoix Couture", "email": os.environ["MAIL_FROM"]},
                                  "to": [{"email": to, "name": order["recipient"]}],
                                  "subject": subject, "textContent": text, "htmlContent": html})
        return answer.is_success
    except httpx.HTTPError:
        return False
