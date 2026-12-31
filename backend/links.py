"""The one place a marketing link is composed, and the QR code that encodes the same link.

A link carries only public values: the city, a channel name and a month-stamped campaign. Never a
shop, intake, quote or reply token. Shop links (`source=shop_link`) are deliberately not built here:
they change who is billed (see `leads.create_lead`), so they are not a marketing channel.
"""
import io
from datetime import datetime, timezone

import segno

# key -> (label, where the link goes). The key is what arrives on the lead as `source`.
CHANNELS = {
    "kijiji": ("Kijiji", "Classified ad"),
    "facebook": ("Facebook", "Page or local group post"),
    "google": ("Google", "Search ad or business profile"),
    "web": ("Website", "A website or email you control"),
    "qr": ("QR code", "Printed handout or counter card"),
}


def tracked_link(base_url: str, city_slug: str, channel: str, now: datetime = None) -> dict:
    """`t4t-{city}-{channel}-{yyyymm}`, the naming rule in docs/LAUNCH_DECISIONS.md section 7.5."""
    if channel not in CHANNELS:
        raise ValueError(f"Unknown channel: {channel}")
    month = (now or datetime.now(timezone.utc)).strftime("%Y%m")
    campaign = f"t4t-{city_slug}-{channel}-{month}"
    label, use = CHANNELS[channel]
    return {"channel": channel, "label": label, "use": use, "campaign": campaign,
            "url": f"{base_url.rstrip('/')}/{city_slug}?source={channel}&campaign={campaign}"}


def qr_svg(url: str) -> str:
    """A printable SVG. Error correction M tolerates the scuffs a counter card collects."""
    out = io.BytesIO()
    segno.make(url, error="m", micro=False).save(out, kind="svg", scale=8, border=4)
    return out.getvalue().decode("utf-8")
