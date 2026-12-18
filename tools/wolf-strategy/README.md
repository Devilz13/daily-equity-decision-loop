# Wolf Strategy public reporting

This is the public reporting bridge for the existing unified W01–W13 Python/Jupyter pack in the separate private Wolves repository. It is not a new trading engine or a second ledger. The site renders a dated paper-simulation checkpoint; no real accounts or broker orders are involved.

## Export a reviewed checkpoint

1. Run the existing Python Wolves pack on the ThinkPad using the approved release and its existing independent accounts. Do not restart, reset, backfill or duplicate a worker merely to generate a public report.
2. Reconcile the checkpoint, rule versions and any execution receipts against the private journal. A stale or missing input remains a gap.
3. From this public repository checkout, run:

    python tools/wolf-strategy/export.py --source ../new-gen-wolves --checkpoint YYYY-MM-DD-US-2330

   Select an actual checkpoint directory. The exporter only accepts original checkpoint records with W01–W12 archived outcomes and W13 explicitly separate. It publishes exact entry/exit descriptions, caps, bounded qualifying symbols, and aggregate dated checkpoint counts; it excludes raw inputs, private events, credentials, account balances and host details.
4. Review the generated content/wolves.json, run node --test, npm run build and npm run check. Commit only the reviewed public snapshot to the DEDL repository. Existing GitHub Pages deployment will render it. Do not commit the private checkout or an access token. For future live pack reports, a source adapter must be validated against the new report format before enabling automatic updates.

Current data is the 11 December 2026 US checkpoint, not current liveness. No return or ranking is calculated without reconciled marks. The historical transaction count was zero. Incomplete W13 runtime evidence is explicitly labelled.

Normal DEDL publication and Telegram delivery are paused until 28 December SGT. Wolf public updates are manually reviewed during the revamp; no additional scheduled ChatGPT work is created.
