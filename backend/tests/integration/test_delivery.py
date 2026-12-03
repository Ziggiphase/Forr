"""Delivery after payment: riders per account, the owner's steps, and the customer confirming receipt."""
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import create_access_token
from app.database import async_session, engine
from app.main import app
from app.models.conversation import Conversation
from app.models.media import Media
from app.models.message import Message
from app.models.notification import Notification
from app.models.payment import Payment
from app.models.user import User
from app.services import orders as orders_service
from app.services.delivery import can_move
from app.services.orders import create_order

ITEMS = [{"product_id": "p1", "name": "Tote", "quantity": 1, "unit_price_kobo": 850_000}]


@pytest.fixture
def sent(monkeypatch):
    """Messages that would have gone to the customer's chat."""
    out = []

    async def fake_send(business, channel, recipient, text):
        out.append(text)

    monkeypatch.setattr(orders_service.channels, "send_text", fake_send)
    return out


async def _order(business, paid=True) -> tuple[str, str]:
    async with async_session() as db:
        conv = Conversation(business_id=business.id, channel="telegram", customer_identifier="chat-1", customer_name="Kemi")
        db.add(conv)
        await db.flush()
        order = create_order(business.id, conv.id, "chat-1", 850_000, ITEMS)
        if paid:
            order.status, order.paid_at = "success", datetime.now(timezone.utc)
        db.add(order)
        await db.commit()
        ids = str(order.id), order.reference
    await engine.dispose()  # TestClient runs on its own event loop
    return ids


async def _client_for(email: str) -> TestClient:
    await engine.dispose()
    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(email)}"
    return client


async def _owner_client(business) -> TestClient:
    async with async_session() as db:
        email = (await db.get(User, business.owner_id)).email
    return await _client_for(email)


def test_allowed_moves():
    assert can_move(None, "preparing") and can_move("preparing", "with_rider") and can_move("with_rider", "received")
    assert can_move("with_rider", "delivered") and can_move("delivered", "received")
    assert not can_move(None, "received")  # the customer can't confirm before it's sent
    assert not can_move("received", "with_rider") and not can_move("delivered", "with_rider")
    assert not can_move("preparing", "teleported")


async def test_end_to_end_delivery(business, sent):
    order_id, reference = await _order(business)
    owner = await _owner_client(business)
    rider = owner.post("/api/v1/riders", json={"name": " Tunde ", "phone": "0803 000 0000", "vehicle": "Motorbike", "plate_number": "LAG-123-XY"})
    assert rider.status_code == 201 and rider.json()["name"] == "Tunde"
    url = f"/api/v1/businesses/{business.id}/orders/{order_id}/delivery"

    # About to hand it over: the customer gets the rider's name and a link to the rider card.
    res = owner.post(url, json={"status": "preparing", "rider_id": rider.json()["id"]})
    assert res.status_code == 200 and res.json()["delivery_status"] == "preparing"
    assert "Your rider is Tunde (photo, phone and vehicle: " in sent[-1] and f"/pay/{reference}/rider" in sent[-1]

    # Handed over: the customer gets a link to confirm.
    assert owner.post(url, json={"status": "with_rider"}).json()["delivery_status"] == "with_rider"
    assert f"/pay/{reference}/done" in sent[-1]

    # The customer's order page shows the rider, and their tap completes the order.
    page = TestClient(app).get(f"/api/v1/pay/{reference}").json()
    assert page["delivery_status"] == "with_rider" and page["rider"]["name"] == "Tunde"
    done = TestClient(app).post(f"/api/v1/pay/{reference}/received")
    assert done.status_code == 200 and done.json()["delivery_status"] == "received" and done.json()["received_at"]
    assert TestClient(app).post(f"/api/v1/pay/{reference}/received").status_code == 200  # a second tap is fine
    assert "is complete" in sent[-1]

    listed = owner.get(f"/api/v1/businesses/{business.id}/orders").json()[0]
    assert listed["delivery_status"] == "received" and listed["rider"]["phone"] == "0803 000 0000"
    await engine.dispose()
    async with async_session() as db:
        notes = (await db.execute(select(Notification).where(Notification.user_id == business.owner_id))).scalars().all()
        msgs = (await db.execute(select(Message).join(Conversation).where(Conversation.business_id == business.id))).scalars().all()
    assert [n.title for n in notes] == ["Order received"]
    assert len(msgs) == 3  # every message to the customer is kept in the Inbox


async def test_steps_that_are_refused(business, sent):
    owner = await _owner_client(business)
    rider_id = owner.post("/api/v1/riders", json={"name": "Ife", "phone": "08030000001"}).json()["id"]
    unpaid_id, _ = await _order(business, paid=False)
    order_id, reference = await _order(business)
    url = f"/api/v1/businesses/{business.id}/orders/{order_id}/delivery"

    unpaid = owner.post(f"/api/v1/businesses/{business.id}/orders/{unpaid_id}/delivery", json={"status": "preparing", "rider_id": rider_id})
    assert unpaid.status_code == 409
    assert owner.post(url, json={"status": "with_rider"}).json()["detail"] == "Choose a rider first."
    assert owner.post(url, json={"status": "received"}).status_code == 400  # only the customer confirms
    assert owner.post(url, json={"status": "delivered"}).status_code == 409  # not sent yet
    assert TestClient(app).post(f"/api/v1/pay/{reference}/received").status_code == 409  # not out yet
    assert sent == []  # nothing refused reached the customer

    # Delivered by the owner, then the customer can still confirm.
    assert owner.post(url, json={"status": "with_rider", "rider_id": rider_id}).status_code == 200
    assert owner.post(url, json={"status": "delivered"}).json()["delivery_status"] == "delivered"
    assert "reply to this message" in sent[-1]
    assert owner.post(url, json={"status": "with_rider"}).status_code == 409
    assert TestClient(app).post(f"/api/v1/pay/{reference}/received").json()["delivery_status"] == "received"


async def test_riders_belong_to_the_account(business, sent):
    owner = await _owner_client(business)
    rider = owner.post("/api/v1/riders", json={"name": "Tunde", "phone": "08030000000"}).json()
    order_id, _ = await _order(business)

    async with async_session() as db:
        other = User(name="Other", email=f"other-{uuid.uuid4().hex[:8]}@example.com", password_hash="x", is_active=True, is_email_verified=True)
        db.add(other)
        await db.commit()
        other_email = other.email
    stranger = await _client_for(other_email)
    assert stranger.get("/api/v1/riders").json() == []
    assert stranger.put(f"/api/v1/riders/{rider['id']}", json={"name": "X", "phone": "00000"}).status_code == 404
    assert stranger.delete(f"/api/v1/riders/{rider['id']}").status_code == 404
    stranger_rider = stranger.post("/api/v1/riders", json={"name": "Not yours", "phone": "08039999999"}).json()

    url = f"/api/v1/businesses/{business.id}/orders/{order_id}/delivery"
    assert owner.post(url, json={"status": "preparing", "rider_id": stranger_rider["id"]}).status_code == 404

    # Removing a rider keeps what the customer was told on the order.
    assert owner.post(url, json={"status": "preparing", "rider_id": rider["id"]}).status_code == 200
    assert owner.delete(f"/api/v1/riders/{rider['id']}").status_code == 204
    await engine.dispose()
    async with async_session() as db:
        order = await db.get(Payment, uuid.UUID(order_id))
        assert order.rider_id is None and order.rider["name"] == "Tunde"
    await engine.dispose()
    assert owner.post(url, json={"status": "with_rider"}).status_code == 200  # still uses the saved details


def png() -> bytes:
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (300, 300), (20, 120, 200)).save(out, "PNG")
    return out.getvalue()


async def test_rider_card(business, sent):
    owner = await _owner_client(business)
    rider = owner.post("/api/v1/riders", json={"name": "Tunde", "phone": "0803 000 0000", "vehicle": "Motorbike", "plate_number": "LAG-123-XY"}).json()
    assert rider["photo_id"] is None
    order_id, reference = await _order(business)
    url = f"/api/v1/businesses/{business.id}/orders/{order_id}/delivery"
    customer = TestClient(app)
    assert customer.get(f"/api/v1/pay/{reference}/rider").status_code == 404  # no rider yet

    # The owner adds a photo; only they can see it from the Riders page.
    photo = owner.put(f"/api/v1/riders/{rider['id']}/photo", files={"file": ("tunde.png", png(), "image/png")})
    assert photo.status_code == 200 and photo.json()["photo_id"]
    assert owner.get(f"/api/v1/riders/{rider['id']}/photo").headers["content-type"] == "image/jpeg"
    assert customer.get(f"/api/v1/riders/{rider['id']}/photo").status_code == 401
    assert customer.get(f"/api/v1/media/{photo.json()['photo_id']}").status_code == 404  # not a public product photo
    assert customer.get(f"/api/v1/pay/{reference}/rider/photo").status_code == 404  # not this order's rider yet

    # Once the rider has the order, the card shows everything; the chat only carries the link.
    owner.post(url, json={"status": "preparing", "rider_id": rider["id"]})
    assert "0803" not in sent[-1] and "LAG-123-XY" not in sent[-1]
    card = customer.get(f"/api/v1/pay/{reference}/rider").json()
    assert card["rider"] == {"name": "Tunde", "phone": "0803 000 0000", "vehicle": "Motorbike", "plate_number": "LAG-123-XY"}
    assert card["rider_photo"] == photo.json()["photo_id"] and card["business_name"] == business.name
    assert customer.get(f"/api/v1/pay/{reference}/rider/photo").status_code == 200
    assert customer.get(f"/api/v1/pay/{reference}").json()["rider_photo"] == photo.json()["photo_id"]

    # A new photo shows on the card; removing it hides it.
    new = owner.put(f"/api/v1/riders/{rider['id']}/photo", files={"file": ("new.png", png(), "image/png")}).json()["photo_id"]
    assert customer.get(f"/api/v1/pay/{reference}/rider").json()["rider_photo"] == new != photo.json()["photo_id"]
    assert customer.get(f"/api/v1/pay/{reference}/rider/photo").status_code == 200
    assert owner.delete(f"/api/v1/riders/{rider['id']}/photo").json()["photo_id"] is None
    assert customer.get(f"/api/v1/pay/{reference}/rider").json()["rider_photo"] is None
    await engine.dispose()
    async with async_session() as db:
        assert (await db.execute(select(Media).where(Media.kind == "rider"))).scalars().all() == []

    # After the customer confirms, the card closes.
    owner.put(f"/api/v1/riders/{rider['id']}/photo", files={"file": ("tunde.png", png(), "image/png")})
    owner.post(url, json={"status": "with_rider"})
    customer.post(f"/api/v1/pay/{reference}/received")
    assert customer.get(f"/api/v1/pay/{reference}/rider").status_code == 410
    assert customer.get(f"/api/v1/pay/{reference}/rider/photo").status_code == 404

    # Deleting the rider deletes the photo too.
    assert owner.delete(f"/api/v1/riders/{rider['id']}").status_code == 204
    await engine.dispose()
    async with async_session() as db:
        assert (await db.execute(select(Media).where(Media.kind == "rider"))).scalars().all() == []


async def test_pickup_orders_are_marked_collected_without_a_rider(business, sent):
    order_id, reference = await _order(business)
    await engine.dispose()
    async with async_session() as db:
        order = await db.get(Payment, uuid.UUID(order_id))
        order.fulfilment, order.contact_phone = "pickup", "0803 111 2222"
        await db.commit()
    owner = await _owner_client(business)
    url = f"/api/v1/businesses/{business.id}/orders/{order_id}/delivery"

    listed = owner.get(f"/api/v1/businesses/{business.id}/orders").json()[0]
    assert listed["fulfilment"] == "pickup" and listed["contact_phone"] == "0803 111 2222" and listed["pickup_address"] == business.address

    assert TestClient(app).post(f"/api/v1/pay/{reference}/received").status_code == 409  # the customer can't skip ahead
    res = owner.post(url, json={"status": "received"})
    assert res.status_code == 200 and res.json()["delivery_status"] == "received"
    assert "Thank you for picking up" in sent[-1]
    assert owner.post(url, json={"status": "received"}).status_code == 400  # already complete
    await engine.dispose()
    async with async_session() as db:
        notes = (await db.execute(select(Notification).where(Notification.user_id == business.owner_id))).scalars().all()
    assert notes == []  # the owner did it, so no "Order received" notification


async def test_delivery_orders_cannot_be_marked_collected(business, sent):
    order_id, _ = await _order(business)
    owner = await _owner_client(business)
    res = owner.post(f"/api/v1/businesses/{business.id}/orders/{order_id}/delivery", json={"status": "received"})
    assert res.status_code == 400
