"""One-off: set every connected business's Paystack subaccount to a 0% Forr share.

Businesses that connected payouts before Forr stopped taking a cut were created with 2%.
Checkout already sends transaction_charge=0, so this only makes the subaccounts agree.
Safe to run more than once. Run from backend/ with the live DATABASE_URL and PAYSTACK_SECRET_KEY:

    PYTHONPATH=. venv/Scripts/python scripts/once/clear_subaccount_charges.py
"""
import asyncio
import sys

from sqlalchemy import select

from app.database import async_session
from app.models.business import Business
from app.services.paystack import PAYSTACK_SECRET_KEY, clear_subaccount_charge


async def main() -> int:
    if not PAYSTACK_SECRET_KEY:
        print("PAYSTACK_SECRET_KEY is not set; nothing to do.")
        return 1
    async with async_session() as db:
        rows = (await db.execute(select(Business.name, Business.paystack_subaccount_code).where(Business.paystack_subaccount_code.is_not(None)))).all()
    failed = 0
    for name, code in rows:
        try:
            await clear_subaccount_charge(code)
            print(f"ok      {code}  {name}")
        except Exception as e:  # keep going; report at the end
            failed += 1
            print(f"FAILED  {code}  {name}: {e}")
    print(f"{len(rows) - failed} of {len(rows)} subaccounts set to 0%.")
    return 1 if failed else 0


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    sys.exit(asyncio.run(main()))
