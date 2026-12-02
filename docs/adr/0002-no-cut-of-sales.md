# 0002: Forr takes no cut of sales; the business pays Paystack's fee

Date: 2 December 2026 · Status: accepted

## Context
Customers pay through Forr's single Paystack account, and each business has a Paystack
subaccount that settles to its bank. Checkout used to send Forr 2% of every order
(`transaction_charge`), with subaccounts created at 2%. It set no `bearer`, so Forr's main
account also paid Paystack's fee (1.5% + ₦100 locally, the ₦100 waived under ₦2,500, capped at
₦2,000). For orders between about ₦2,500 and ₦20,000, the fee was larger than the 2%, so Forr
lost money on typical orders. The site never told owners about the 2%.

## Decision
- Forr earns only from subscriptions. Checkout sends `transaction_charge: 0` and
  `bearer: "subaccount"`, so the whole payment goes to the business, minus Paystack's fee.
- New subaccounts are created at 0%. `scripts/once/clear_subaccount_charges.py` sets existing
  ones to 0%.
- The business pays the fee, not the customer. The customer pays the listed price, and owners
  build the fee into their prices, the same way they already handle POS charges. The fee is
  never hidden. `payments.fee_kobo` records what Paystack reported (or an estimate if it didn't
  say). The order page shows the sale, the Paystack fee and the amount paid to the bank. Pricing
  and the payout card say Forr takes no cut.

## Consequences
- Forr never loses money on a sale, and owners' bank alerts match the order page.
- Orders paid before this change have no fee recorded. They were split 98/2.
- Adding the fee on top for customers, or covering it as a plan perk, is still possible later.
  Either would be a per-business setting on top of `fee_kobo`.
