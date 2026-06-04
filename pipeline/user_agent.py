"""Canonical User-Agent string for every HTTP client in the pipeline.

ONE string. ONE format. ONE source of truth. Bracket-form with a contact email
is the established pattern (matches pipeline/constants.py:USER_AGENT). Anything
that makes an HTTP request to a federal data source MUST import this and use it.

The contact email is read from the `WB_CONTACT_EMAIL` environment variable (set
it in a local `.env`, which is git-ignored). Several federal sources (e.g. SEC)
require a real contact in the User-Agent and will return 403 without one, so set
your own before running the scrapers. If unset, a placeholder is used.

Rationale: every diverged copy (a bare email without brackets, a
`Mozilla/5.0 (Windows NT 10.0...) fincen-...` form, etc.) creates a separate
fingerprint at the source server. Multiple fingerprints from one project look
like multiple clients to rate limiters and content moderators, which has bitten
the FTC scrape historically. One UA, one whitelisted identity.
"""

import os

CONTACT_EMAIL = os.environ.get("WB_CONTACT_EMAIL", "<your-contact-email>")
USER_AGENT = f"fincen-whistleblower-analysis [{CONTACT_EMAIL}]"
