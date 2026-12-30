# Feature: pickup-order-alerts

## Objective
Alert the store team when a store-pickup order arrives: automatic email plus a blinking button in the Odoo backend.

## Why
Pickup orders are prepared by the store; today nothing tells the team one has arrived.

## Scope
- Trigger: confirmation of a `sale.order` with `t4_delivery_method = 'pickup'` (unpaid bank-transfer orders alert only once confirmed).
- New group "Taller4 store team": receives the email and sees the button. Implies "Sales: All Documents" so members can open the orders.
- Blinking systray button with the pending count; click opens the pending list.
- A "mark as handled" action on the order clears it from the alert.
- Out of scope: customer-facing emails, deployment, push, PR.

## Constraints
- A mail failure must never block order confirmation (queued mail).
- One email per order, even if confirmed again.
- UI copy and comments in Spanish (es_CL), per the module convention.
- Blink respects `prefers-reduced-motion`.

## Tasks
- [x] T1 Store team group, pickup pending/handled state on `sale.order`, queued email on confirmation, form button and filter. Test-first. (delegated: writer trigger)
- [x] T2 Backend blinking systray button (OWL, polling). (delegated: same writer)

## Acceptance
- Confirming a pickup order queues exactly one email to the store team; a shipping order queues none.
- Pending count includes confirmed, unhandled pickup orders only; non-members get no button.
- Module upgrades cleanly on local DB `taller4` and the module test suite passes.

## Delivery
`ask-on-risk`; forecast about 250 authored lines.

## Evidence
- Engram mirror: pending (memory tools unavailable in this session).
- Route: delegated direct (writer trigger). Work-unit commit: `fbff885` (T1 and T2; they share the manifest).
- RED: `python odoo-bin -c odoo.conf -d taller4 -u web_taller4 --test-enable --test-tags /web_taller4:TestPickupAlert --stop-after-init` gave 1 error in setUpClass (`web_taller4.group_t4_store_team` not found).
- GREEN: `--test-tags /web_taller4` gave 0 failed, 0 errors of 139 tests (11 pickup-alert tests). After adding the public-user checkout test, `/web_taller4:TestPickupAlert` gave 0 failed, 0 errors of 12 tests.
- `web.assets_backend` built from an odoo shell: no SCSS errors; JS module and OWL template present; `node --check` on the systray JS passed.
- Not verified: the systray button in a real browser (no `websocket-client` in the venv), and real email delivery.
- Decisions: recipients are team members with email whose companies include the order's company; the team group has no default members; orders already confirmed for pickup before the upgrade count as pending.

## Next step
Assign users to the "Equipo de tienda Taller4" group and check the button in the browser.
