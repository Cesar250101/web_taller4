# Feature: pickup-order-alerts

## Objective
Alert the store team about every completed Taller4 web order (shipping or pickup): automatic email plus a blinking button in the Odoo backend.

## Why
The store prepares web orders; today nothing tells the team one has arrived. Scope was widened from pickups only to every web order at the user's request.

## Scope
- Trigger: a `sale.order` of the Taller4 website finishing checkout: `sent` (e.g. pending bank transfer) or `sale`/`done`. Never draft carts, other websites or orders without a website. A quotation emailed from the backend is not a finished checkout.
- Group "Taller4 store team": receives the email and sees the button. Implies "Sales: All Documents".
- Blinking systray button "Pedidos" with the pending count; click opens the pending list.
- Email and list show delivery method and state.
- "Marcar pedido como atendido" clears an order from the alert.
- Orders completed before the upgrade are marked handled by a migration.
- Out of scope: customer-facing emails, deployment, push, PR.

## Constraints
- A mail failure must never block checkout or confirmation (queued mail).
- One email per order, including `sent` and later confirmed.
- UI copy and comments in Spanish (es_CL), per the module convention.
- Blink respects `prefers-reduced-motion`.

## Tasks
- [x] T1 Store team group, pickup pending/handled state on `sale.order`, queued email on confirmation, form button and filter. Test-first. (delegated: writer trigger)
- [x] T2 Backend blinking systray button (OWL, polling). (delegated: same writer)
- [x] T3 Widen the alert from pickups to every completed web order, rename accordingly and migrate previous orders. Reason: the user changed the scope. Test-first. (delegated: same writer)

## Acceptance
- A completed Taller4 order (shipping or pickup) queues exactly one email to the store team; a draft cart, another website or no website queues none.
- A transfer order alerts when `sent` and does not alert again when confirmed.
- Pending count includes completed, unhandled orders in `sent`/`sale`/`done`; non-members get no button.
- Previously completed orders are not pending after the upgrade.
- Module upgrades cleanly on local DB `taller4` and the module test suite passes.

## Delivery
`ask-on-risk`; forecast about 250 authored lines; T1-T3 ended near 600, to be weighed before any PR.

## Evidence
- Engram mirror: pending (memory tools unavailable in this session).
- Route: delegated direct (writer trigger). Work-unit commit: `fbff885` (T1 and T2; they share the manifest).
- RED: `python odoo-bin -c odoo.conf -d taller4 -u web_taller4 --test-enable --test-tags /web_taller4:TestPickupAlert --stop-after-init` gave 1 error in setUpClass (`web_taller4.group_t4_store_team` not found).
- GREEN: `--test-tags /web_taller4` gave 0 failed, 0 errors of 139 tests (11 pickup-alert tests). After adding the public-user checkout test, `/web_taller4:TestPickupAlert` gave 0 failed, 0 errors of 12 tests.
- `web.assets_backend` built from an odoo shell: no SCSS errors; JS module and OWL template present; `node --check` on the systray JS passed.
- Not verified: the systray button in a real browser (no `websocket-client` in the venv), and real email delivery.
- Decisions: recipients are team members with email whose companies include the order's company; the team group has no default members; orders already confirmed for pickup before the upgrade count as pending.


### T3
- Work-unit commit: `735189a`.
- RED: `/web_taller4:TestOrderAlert` gave 9 failed, 7 errors of 17 tests.
- GREEN: `/web_taller4` gave 0 failed, 0 errors of 145 tests (17 order-alert tests).
- `web.assets_backend` rebuilt: no SCSS errors, new JS and template present, old ones absent.
- Local `taller4` at 16.0.2.0.12: old XML ids, template and columns gone. It had only 6 draft Taller4 carts, so the migration marked 0 real orders; its behaviour is covered by the test.
- Completion is recorded in `t4_order_completed` from `action_quotation_sent`, `action_confirm` and `payment.transaction._set_pending` (the last one covers orders already `sent`). The inherit of `payment.transaction` lives in `models/sale_order.py`.

## Next step
Assign users to the "Equipo de tienda Taller4" group and check the button in the browser.
