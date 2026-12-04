# The Forr Riders bot

One Telegram bot for every business's riders (`backend/app/services/rider_bot.py`). Riders don't
log in to Forr: they chat with the bot.

## What it does
- **Joining:** each account has an invite link (Riders page). A rider taps it, and the bot asks
  for name, phone (share button or typed), vehicle, plate (or Skip) and a photo of their face (or
  Skip). The rider is added to that account and the owner gets a notification. A rider the owner
  already added by hand, with the same phone number, is connected instead of added twice.
- **Availability:** riders tap 🟢 Go online / ⚪ Go offline. "On a delivery" is worked out from
  their orders. The Riders page shows Online, On a delivery, Offline or Not on Telegram.
- **Removing:** when the owner removes a rider, the bot tells them.
- Getting a new invite link stops the old one working. Riders who already joined stay.
- `/cancel` stops a sign-up part-way.

## Automatic dispatch (`services/dispatch.py`)
With **Assign delivery orders automatically** on (Riders page; on by default):
1. A delivery order is paid. The online rider who has waited longest since their last job gets it
   in the bot: pickup and delivery address, landmark, map link, items, note, with **Accept** /
   **Decline**. The customer's name and phone appear only after they accept.
2. Decline, or no answer in 3 minutes: the next online rider gets it. Two unanswered offers in a
   row set the rider offline (they're told). Going offline passes their offer on.
3. Accept: the order is theirs and the customer gets the rider card. **Picked up** tells the
   customer it's on the way; **Delivered** asks the customer to confirm, and frees the rider.
4. Nobody available: the order waits, the owner gets one notification, and it goes to the first
   rider who comes online or finishes a job. Orders wait up to 2 days, then only the owner can
   assign them.
- A rider gets one offer at a time and none while on a delivery, across all the shops they ride for.
- The owner can always choose a rider on the Orders page; a waiting offer is then withdrawn.
- Pickup orders, and orders from before checkout asked for delivery or pickup, aren't dispatched.
- The worker checks every 20 seconds for offers that ran out and orders still waiting.

## Setting it up (live)
1. In Telegram, open **@BotFather**, send `/newbot`, and pick a name ("Forr Riders") and a
   username ending in `bot`. Optional: `/setuserpic`, `/setdescription` ("Delivery jobs from
   shops on Forr") and `/setabouttext`.
2. In Render → forr-backend → Environment, add `RIDER_BOT_TOKEN` with the token BotFather gave
   you. Save; Render redeploys.
3. On start, the backend tells Telegram to send the bot's messages to
   `PUBLIC_BASE_URL/api/v1/webhooks/rider-bot`, with a secret only Forr and Telegram know.
4. Open the Riders page: the invite link appears.

## Locally
Without `PUBLIC_BASE_URL`, the backend reads the bot's messages by polling, which **removes the
bot's webhook**. So use a second test bot from BotFather in your local `.env`, never the live
token. (If it happens by mistake, restarting the live backend sets the webhook again.)
