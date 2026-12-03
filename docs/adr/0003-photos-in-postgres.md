# 0003: Product and customer photos, stored in Postgres for now

Date: 3 December 2026 · Status: accepted

## Context
Customers on WhatsApp and Telegram ask "send me a picture" before they buy. The agent could only
send text. Customers also send photos ("do you have this?") when they don't know a product's
name, and Forr ignored those.

The owner decided:
- The agent sends a product's photo when asked.
- The owner, not the AI, handles photos customers send. Vision models aren't reliable enough yet.

Hosting is still on free tiers: Render's disk is wiped on every deploy, and there's no object
storage account.

## Decision
- **Storage:** photos go in a `media` table in Postgres (`kind` = `product` or `customer`).
  Every photo is re-encoded with Pillow: turned upright, metadata (including location) stripped,
  resized to at most 1280 px, saved as JPEG. That's about 100–200 KB each. Neon's free 0.5 GB holds
  a few thousand. Only `services/media.py` and `api/media.py` know where photos live.
- **Serving:**
  - Product photos are public at `/api/v1/media/{id}` (a random UUID), because WhatsApp fetches
    photos by URL.
  - Customer photos are served only to the business's owner, at
    `/api/v1/businesses/{id}/media/{id}`.
- **In messages:** a photo is a `[photo:<id>]` marker before its caption. The Inbox shows the
  picture, the worker sends it as a photo, and the AI sees "(photo)". The worker only sends
  markers for the business's own product photos, so a marker the model invents is dropped.
- **Agent:** the `send_product_photo` tool is offered only when a product has a photo. It sends
  at most 3, each captioned with name and price.
- **Customer photos:** the photo is downloaded and kept, and the chat goes to "Needs you". The
  customer is told someone will look, and the owner gets a notification. A photo that can't be
  downloaded is still recorded as a message.

## Consequences
- No new account or keys. Backups and deletion follow the business: deleting a business deletes
  its photos.
- The database grows with photos. Move to object storage (Cloudinary, Supabase Storage or R2)
  before Neon's limit, or when there are many businesses. Only the two modules above change.
- One photo per product for now. Several angles per product can come later.
- Rider photos (added later, kind `rider`) belong to the account like riders do (`owner_id`, no
  business). They aren't sent in the chat: customers see them on the rider card,
  `/pay/{reference}/rider`, only while that rider is bringing their order.
- Owners can't send photos from the Inbox yet.
