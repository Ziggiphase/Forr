"""Every business- or conversation-scoped route must check ownership through the shared
dependency (roadmap 13c), so a new route can't forget it. Runs without a database."""
from fastapi.routing import APIRoute

from app.api.deps import get_current_admin, get_owned_business, get_owned_conversation
from app.main import app

# Called by Twilio/Telegram, not by a signed-in owner: they check signatures instead.
# The admin area reaches every business on purpose; it requires an admin (tested below).
PUBLIC_PREFIXES = ("/api/v1/webhooks/", "/api/v1/admin/")


def _depends_on(dependant, target) -> bool:
    return any(d.call is target or _depends_on(d, target) for d in dependant.dependencies)


def test_scoped_routes_use_the_shared_ownership_check():
    missing = []
    for route in app.routes:
        if not isinstance(route, APIRoute) or route.path.startswith(PUBLIC_PREFIXES):
            continue
        for param, check in (("{business_id}", get_owned_business), ("{conversation_id}", get_owned_conversation)):
            if param in route.path and not _depends_on(route.dependant, check):
                missing.append(f"{sorted(route.methods)} {route.path}")
    assert missing == [], "These routes don't use the shared ownership check:\n" + "\n".join(missing)


def test_the_check_is_actually_found():
    """Guard against the test above passing because it matched nothing."""
    scoped = [r for r in app.routes if isinstance(r, APIRoute) and "{business_id}" in r.path and not r.path.startswith(PUBLIC_PREFIXES)]
    assert len(scoped) >= 25
    assert all(_depends_on(r.dependant, get_owned_business) for r in scoped)


def test_admin_routes_require_an_admin():
    admin = [r for r in app.routes if isinstance(r, APIRoute) and r.path.startswith("/api/v1/admin/")]
    assert admin and all(_depends_on(r.dependant, get_current_admin) for r in admin)
