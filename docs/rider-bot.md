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
