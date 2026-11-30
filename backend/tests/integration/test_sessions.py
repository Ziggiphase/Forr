"""Cookie sessions, refresh, logout, suspension and the admin check (Site Blueprint, section 8)."""
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_admin
from app.core.security import ACCESS_COOKIE, REFRESH_COOKIE, get_password_hash
from app.database import async_session, engine
from app.main import app
from app.models.user import User

PASSWORD = "password-123"


async def _user(email="sam@example.com", **extra) -> None:
    async with async_session() as db:
        db.add(User(name="Sam", email=email, password_hash=get_password_hash(PASSWORD), is_active=True, is_email_verified=True, **extra))
        await db.commit()
    await engine.dispose()  # TestClient runs on its own event loop


def _login(client, email="sam@example.com", password=PASSWORD):
    return client.post("/api/v1/auth/login", data={"username": email, "password": password})


async def test_login_sets_httponly_cookies_that_authenticate():
    await _user()
    client = TestClient(app)
    res = _login(client)
    assert res.status_code == 200
    set_cookie = ", ".join(res.headers.get_list("set-cookie"))
    assert ACCESS_COOKIE in set_cookie and REFRESH_COOKIE in set_cookie and "HttpOnly" in set_cookie
    # No Authorization header: the cookie alone signs the request in.
    assert client.get("/api/v1/users/me").json()["email"] == "sam@example.com"


async def test_refresh_renews_the_session_and_logout_ends_it():
    await _user()
    client = TestClient(app)
    _login(client)
    client.cookies.delete(ACCESS_COOKIE)  # as if the short-lived cookie expired
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.post("/api/v1/auth/refresh").status_code == 200
    assert client.get("/api/v1/users/me").status_code == 200

    assert client.post("/api/v1/auth/logout").status_code == 200
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.post("/api/v1/auth/refresh").status_code == 401


async def test_changing_the_password_ends_other_sessions():
    await _user()
    phone, laptop = TestClient(app), TestClient(app)
    _login(phone)
    _login(laptop)
    res = laptop.post("/api/v1/users/me/password", json={"current_password": PASSWORD, "new_password": "new-password-2"})
    assert res.status_code == 200
    phone.cookies.delete(ACCESS_COOKIE)
    assert phone.post("/api/v1/auth/refresh").status_code == 401  # the other device has to log in again
    laptop.cookies.delete(ACCESS_COOKIE)
    assert laptop.post("/api/v1/auth/refresh").status_code == 200  # the device that changed it stays in


async def test_suspended_users_cannot_log_in_or_use_the_api():
    await _user(status="suspended")
    client = TestClient(app)
    res = _login(client)
    assert res.status_code == 403 and "suspended" in res.json()["detail"]

    await _user(email="kim@example.com")
    client = TestClient(app)
    _login(client, email="kim@example.com")
    async with async_session() as db:
        from sqlalchemy import select

        kim = (await db.execute(select(User).where(User.email == "kim@example.com"))).scalar_one()
        kim.status = "suspended"
        await db.commit()
    await engine.dispose()
    assert client.get("/api/v1/users/me").status_code == 403


async def test_admin_check_hides_the_admin_area_from_owners():
    owner = User(email="o@example.com", role="owner", is_active=True)
    admin = User(email="a@example.com", role="admin", is_active=True)
    with pytest.raises(HTTPException) as err:
        await get_current_admin(owner)
    assert err.value.status_code == 404
    assert await get_current_admin(admin) is admin
    # Roles are never settable from the app.
    await _user()
    client = TestClient(app)
    _login(client)
    client.put("/api/v1/users/me", json={"name": "Sam", "role": "admin"})
    assert client.get("/api/v1/users/me").json()["role"] == "owner"
