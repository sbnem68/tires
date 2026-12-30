"""Offer photographs: what a shop sent us pictures of, and what the driver gets to see.

Why this exists: the driver is choosing between sets they cannot touch. A price and a brand name are
not enough to feel confident about a tire; the shop's own pictures of the actual set are. So every
offer may carry 3 to 11 photographs, and they are part of the public offer - not an operator-only
attachment.

Rules this module keeps
- Only real photographs. The bytes are decoded with Pillow before anything is stored, so a renamed
  executable or a truncated upload is refused rather than served back to a browser.
- No metadata leaves the building. Every picture is re-encoded from its decoded pixels, which strips
  EXIF - including the GPS coordinates a phone camera writes - and normalises orientation. A shop's
  pixel content may still identify a shop; removing metadata does not remove signs or watermarks.
- Bounded. Long edge is capped at 1600px and the re-encode keeps a picture under 2 MB, which is what
  the column's check constraint allows.
- A set, not a pile. Duplicate pictures are refused by digest, and positions stay 1..11 with no gaps,
  so "the first picture the driver sees" is always position 1.
"""
import hashlib
import io
from typing import Iterable, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import models

MIN_PHOTOS = 3          # fewer than this and an offer looks like it has something to hide
MAX_PHOTOS = 11         # past this the strip stops being something a person scrolls
MAX_UPLOAD_BYTES = 8_000_000  # accept a big phone photo, then shrink it
MAX_EDGE = 1600
JPEG_QUALITY = 82


class PhotoError(Exception):
    """Something a driver's picture should not be. Carries the status the API should return."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _pil():
    """Pillow is a declared dependency; failing loudly beats storing bytes we never looked at."""
    try:
        from PIL import Image, ImageOps
    except ModuleNotFoundError as exc:  # pragma: no cover - only when the dependency is missing
        raise PhotoError("Photo support is not installed on this server.", 503) from exc
    Image.MAX_IMAGE_PIXELS = 40_000_000  # refuse a decompression bomb rather than exhaust memory
    return Image, ImageOps


def prepare(raw: bytes) -> dict:
    """Decode, orient, shrink and re-encode one upload. Returns the bytes we will store."""
    if not raw:
        raise PhotoError("That file was empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise PhotoError("That picture is too large. Send one under 8 MB.")
    Image, ImageOps = _pil()
    try:
        with Image.open(io.BytesIO(raw)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(raw)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            img.thumbnail((MAX_EDGE, MAX_EDGE))
            out = io.BytesIO()
            img.save(out, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    except PhotoError:
        raise
    except Exception:  # Pillow raises a wide range for a file that is not an image
        raise PhotoError("That file is not a picture we can read. Send a JPEG, PNG or WebP photo.")
    data = out.getvalue()
    if len(data) > 2_000_000:
        # A 1600px JPEG should never land here; if it does, refuse rather than store something the
        # column will reject with a database error the operator cannot act on.
        raise PhotoError("That picture could not be shrunk enough. Try a smaller one.")
    return {
        "data": data,
        "content_type": "image/jpeg",
        "byte_size": len(data),
        "width": img.width,
        "height": img.height,
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def photos_of(session: Session, offer_id: UUID) -> list[models.OfferPhoto]:
    return list(session.scalars(
        select(models.OfferPhoto)
        .where(models.OfferPhoto.offer_id == offer_id)
        .order_by(models.OfferPhoto.position)
    ).all())


def coverage(session: Session, offer: models.ShopOffer) -> dict:
    """How the offer's pictures stand. `needs_more` is a prompt for the operator, not a wall.

    Counted in the database rather than read off the relationship: a picture added a moment ago is not
    in the collection the offer was loaded with, and an operator who has just uploaded one should not
    be told the offer still has none.
    """
    count = int(session.scalar(
        select(func.count(models.OfferPhoto.id)).where(models.OfferPhoto.offer_id == offer.id)
    ) or 0)
    return {
        "count": count,
        "minimum": MIN_PHOTOS,
        "maximum": MAX_PHOTOS,
        "needs_more": count < MIN_PHOTOS,
        "remaining": max(0, MAX_PHOTOS - count),
    }


def add(session: Session, offer: models.ShopOffer, raw: bytes,
        caption: Optional[str] = None, shop_token: Optional[str] = None) -> dict:
    """Attach one picture to an offer. Refuses a twelfth; the same picture returns the one attached.

    Returning the existing row rather than a conflict makes a retry after a lost response succeed:
    the picture is already on the offer, which is exactly what the caller wanted.
    """
    existing = photos_of(session, offer.id)
    if len(existing) >= MAX_PHOTOS:
        raise PhotoError(f"This offer already has {MAX_PHOTOS} pictures, which is the maximum.", 409)
    prepared = prepare(raw)
    same = next((p for p in existing if p.sha256 == prepared["sha256"]), None)
    if same is not None:
        return {"photo": serialize(same, shop_token=shop_token), "coverage": coverage(session, offer),
                "already_attached": True}
    position = max((p.position for p in existing), default=0) + 1
    photo = models.OfferPhoto(
        offer_id=offer.id, position=position, caption=(caption or "").strip()[:120] or None,
        **prepared,
    )
    session.add(photo)
    session.flush()
    return {"photo": serialize(photo, shop_token=shop_token), "coverage": coverage(session, offer)}


def remove(session: Session, offer: models.ShopOffer, photo_id: UUID) -> dict:
    """Delete one picture and close the gap, so positions stay 1..n."""
    photo = session.get(models.OfferPhoto, photo_id)
    if photo is None or photo.offer_id != offer.id:
        raise PhotoError("That picture is not on this offer.", 404)
    session.delete(photo)
    session.flush()
    _renumber(session, offer.id)
    session.flush()
    return {"deleted": str(photo_id), "coverage": coverage(session, offer)}


def reorder(session: Session, offer: models.ShopOffer, photo_ids: Iterable[UUID]) -> dict:
    """Put the pictures in the order the operator wants. Every picture must be named exactly once."""
    wanted = [str(p) for p in photo_ids]
    existing = {str(p.id) for p in photos_of(session, offer.id)}
    if sorted(wanted) != sorted(existing):
        raise PhotoError("Name every picture on this offer exactly once when reordering.")
    for index, photo_id in enumerate(wanted, start=1):
        session.get(models.OfferPhoto, UUID(photo_id)).position = index
    session.flush()
    return {"coverage": coverage(session, offer)}


def set_caption(session: Session, offer: models.ShopOffer, photo_id: UUID, caption: str) -> dict:
    photo = session.get(models.OfferPhoto, photo_id)
    if photo is None or photo.offer_id != offer.id:
        raise PhotoError("That picture is not on this offer.", 404)
    photo.caption = (caption or "").strip()[:120] or None
    session.flush()
    return {"photo": serialize(photo)}


def _renumber(session: Session, offer_id: UUID) -> None:
    for index, photo in enumerate(photos_of(session, offer_id), start=1):
        if photo.position != index:
            photo.position = index
    session.flush()


def public_url(photo: models.OfferPhoto) -> str:
    return f"/api/public/offers/{photo.offer_id}/photos/{photo.id}"


def shop_url(token: str, photo: models.OfferPhoto) -> str:
    return f"/api/shop/{token}/offers/{photo.offer_id}/photos/{photo.id}"


PUBLIC_ANGLE_LABELS = ("Full set", "Tread depth", "Sidewall size", "DOT / extra")


def public_caption(caption: Optional[str]) -> Optional[str]:
    """Return only a known angle, never arbitrary shop-authored public text."""
    value = (caption or "").strip().casefold()
    return next((label for label in PUBLIC_ANGLE_LABELS if label.casefold() == value), None)


def serialize(photo: models.OfferPhoto, shop_token: Optional[str] = None,
              public_safe: bool = False) -> dict:
    """What the browser needs to draw one picture.

    Public driver views emit `/api/public/offers/...` (strictly gated on live freshness). Shop views
    pass `shop_token` so a shop can always see its own uploaded photos on draft, unconfirmed, or
    paused offers without hitting a 404.
    """
    return {
        "id": str(photo.id),
        "url": shop_url(shop_token, photo) if shop_token else public_url(photo),
        "width": photo.width,
        "height": photo.height,
        "caption": public_caption(photo.caption) if public_safe else photo.caption,
    }


def serialize_many(photos: Iterable[models.OfferPhoto], shop_token: Optional[str] = None,
                   public_safe: bool = False) -> list[dict]:
    return [serialize(p, shop_token=shop_token, public_safe=public_safe) for p in photos]


def photo_strip(session: Session, offer_id: UUID, limit: int = MAX_PHOTOS,
                shop_token: Optional[str] = None, public_safe: bool = False) -> list[dict]:
    """The ordered strip for one offer, without loading the bytes."""
    rows = session.scalars(
        select(models.OfferPhoto)
        .where(models.OfferPhoto.offer_id == offer_id)
        .order_by(models.OfferPhoto.position)
        .limit(limit)
    ).all()
    return serialize_many(rows, shop_token=shop_token, public_safe=public_safe)


def count_for_offers(session: Session, offer_ids: list[UUID]) -> dict[str, int]:
    if not offer_ids:
        return {}
    rows = session.execute(
        select(models.OfferPhoto.offer_id, func.count(models.OfferPhoto.id))
        .where(models.OfferPhoto.offer_id.in_(offer_ids))
        .group_by(models.OfferPhoto.offer_id)
    ).all()
    return {str(offer_id): int(count) for offer_id, count in rows}
