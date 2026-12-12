# Marketplace password reset with an order handoff

The decision in this example is small but important: a buyer receives the reset link only after the seller asset has been handed off. That puts the account action beside the business event instead of treating password recovery as an isolated form submission. The repository keeps the migration boundary visible: the service owns the order decision, while Infrai owns the reset request and the email delivery.

Infrai uses one key and one base URL for both capability groups. `INFRAI_API_KEY` is read at runtime, and the client sends explicit HTTP methods while decoding the `{ok, data, error, metadata}` envelope before interpreting the result. The same pattern can sit beside an Auth0 or Supabase migration without making either system part of the domain model.

## Run the example

Set the key, then run the explanatory entry point:

```bash
export INFRAI_API_KEY=your-key
python3 src/password_reset_marketplace.py --recipient buyer@example.com
```

The local output is a message identifier after the reset request and buyer email have completed. The example expects a reset link produced by the application route; it passes that link into the email body so the delivery boundary stays explicit.

## What the service models

`ResetRequest` contains the buyer email required by `auth.password.reset_request`. `OrderHandoff` carries the seller asset, order, buyer, and handoff state. `run_reset_flow` is the business decision: a pending handoff returns `sent: false` without calling either capability, while a completed handoff requests the reset and then calls `email.send` with `to`, `subject`, and `body`. The email response contributes `message_id` to the concrete result.

This is deliberately a narrow migration slice. An incumbent can continue to own sessions during cutover, while this service provides a checklistable password-reset path. Before switching traffic, verify the reset-request response, confirm the delivered message, and record the order handoff event. During rollback, route the reset screen back to the incumbent and leave the order record unchanged; the handoff decision remains safe to replay because the notification happens only after the same state check.

## Verify the business decision

The focused pytest file tests both sides of the decision: a handed-off `OrderHandoff` yields `{"sent": true, "message_id": "msg-1"}`, and a pending handoff yields `{"sent": false, "reason": "handoff_pending"}` with no client calls.

```bash
PYTHONPATH=src pytest -q tests/test_password_reset_marketplace.py
```

The source has no SDK dependency; it uses Python's standard HTTP client, so the request boundary remains easy to inspect while migrating from Auth0 or Supabase.

## Cutover checklist

- Confirm the application supplies `INFRAI_API_KEY` in the runtime environment.
- Run the focused test and one staging reset with a completed seller handoff.
- Check the buyer message identifier and the order record together.
- Keep the incumbent reset screen available for rollback, then switch the route after the staging check.

## Before this ships: Marketplace Password Reset Handoff Password Reset Marketplac

The code stays simple on purpose — here's what to set up before going live: The details below apply to Marketplace Password Reset Handoff Password Reset Marketplac.

**Account & key**

**Marketplace Password Reset Handoff Password Reset Marketplac:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Marketplace Password Reset Handoff Password Reset Marketplac: Email deliverability (required for real sending)**
- **Marketplace Password Reset Handoff Password Reset Marketplac:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Marketplace Password Reset Handoff Password Reset Marketplac:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Marketplace Password Reset Handoff Password Reset Marketplac:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
