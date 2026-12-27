"""Planted sample feedback used by the demo and the evaluation gates.

The sample spans three months. Pricing complaints rise in the last month,
reliability carries the urgent enterprise accounts, reporting earns praise,
and three offline mode requests match no seed theme so emergent discovery
has something real to find.
"""

from __future__ import annotations

import json

# date, segment, channel, account, monthly revenue, rating, text
ROWS = [
    ("2026-09-03", "enterprise", "support", "Northwind Retail", 4200, 2, "The dashboard export crashed again during our board review and the report failed to load."),
    ("2026-09-05", "mid-market", "survey", "Helios Health", 1400, 4, "Reporting is excellent now. The new chart export is fast and the dashboard is easy to share."),
    ("2026-09-08", "smb", "in-app", "Copper Cafe Group", 180, 3, "Setup took an afternoon. Onboarding emails helped but inviting the team was confusing."),
    ("2026-09-10", "enterprise", "support", "Atlas Logistics", 5100, 1, "Urgent: the Salesforce integration sync fails every time and our team is blocked before a deadline."),
    ("2026-09-12", "mid-market", "survey", "Brightpath Legal", 950, 4, "We love the reporting dashboard. Metrics export in one click is genuinely useful."),
    ("2026-09-15", "smb", "review", "Fern Studio", 120, 2, "The price per seat is expensive for a small team. Pricing needs a starter discount."),
    ("2026-09-17", "enterprise", "call", "Northwind Retail", 4200, 3, "SSO setup and permission roles are solid, but the audit log export is missing detail for compliance."),
    ("2026-09-19", "mid-market", "support", "Kite Financial", 1600, 2, "Pages are slow since the update. Loading the accounts screen takes forever."),
    ("2026-09-22", "smb", "in-app", "Petal Bakery", 90, 5, "Onboarding was smooth and setup finished in an hour. Great first week experience."),
    ("2026-09-24", "enterprise", "survey", "Atlas Logistics", 5100, 2, "Support ticket response time was poor. No reply for two days on an urgent ticket."),
    ("2026-09-26", "mid-market", "in-app", "Helios Health", 1400, 3, "The mobile app on Android is laggy and the phone app crashes when we upload photos."),
    ("2026-09-28", "smb", "survey", "Copper Cafe Group", 180, 4, "Navigation is clean and finding reports is easy. Usability improved a lot."),
    ("2026-10-02", "enterprise", "support", "Meridian Bank", 6800, 1, "Critical error again: the billing invoice export is broken and finance is blocked. Contact me at ops@meridian.example or 415-555-0132."),
    ("2026-10-04", "mid-market", "survey", "Brightpath Legal", 950, 3, "The Slack integration works well. A webhook for case updates would make it perfect."),
    ("2026-10-06", "smb", "review", "Fern Studio", 120, 3, "Good product, but the pricing page is unclear about what each plan costs per seat."),
    ("2026-10-08", "enterprise", "call", "Northwind Retail", 4200, 2, "Performance is painful at month end. Dashboard loading timeout happens every time."),
    ("2026-10-10", "mid-market", "support", "Kite Financial", 1600, 2, "The app crashed and we lost data in a saved view. This is the third time and leadership is asking questions."),
    ("2026-10-13", "smb", "in-app", "Petal Bakery", 90, 4, "Support replied in an hour and the agent was helpful. Thank you."),
    ("2026-10-15", "enterprise", "survey", "Atlas Logistics", 5100, 3, "Reporting analytics are powerful. We still need a scheduled export for weekly metrics."),
    ("2026-10-17", "mid-market", "in-app", "Helios Health", 1400, 2, "Onboarding new clinics is hard. Import data steps are confusing and activation stalls."),
    ("2026-10-20", "smb", "survey", "Copper Cafe Group", 180, 2, "Too many clicks to approve an order. The workflow feels cluttered and hard to find things."),
    ("2026-10-22", "enterprise", "support", "Meridian Bank", 6800, 2, "Security review found permission gaps. Access control needs finer roles before our audit."),
    ("2026-10-24", "mid-market", "review", "Brightpath Legal", 950, 5, "Fast, reliable, and the dashboard chart quality is excellent. Best reporting we have used."),
    ("2026-10-27", "smb", "in-app", "Fern Studio", 120, 3, "We need offline mode for field teams visiting client sites without signal."),
    ("2026-10-29", "mid-market", "survey", "Kite Financial", 1600, 3, "Offline mode would help our field teams finish inspections on site and sync later."),
    ("2026-11-02", "enterprise", "call", "Northwind Retail", 4200, 1, "The renewal quote jumped again. Pricing at this level means we will cancel unless there is a discount."),
    ("2026-11-04", "enterprise", "support", "Atlas Logistics", 5100, 1, "Urgent outage: the service was completely down for our depots and dispatch was blocked."),
    ("2026-11-05", "mid-market", "survey", "Helios Health", 1400, 2, "The new pricing is expensive. Our billing invoice rose with no warning and finance is frustrated."),
    ("2026-11-07", "smb", "review", "Petal Bakery", 90, 2, "Price went up again. For a small bakery the cost per seat is hard to justify."),
    ("2026-11-09", "enterprise", "survey", "Meridian Bank", 6800, 2, "Renewal pricing is the top issue now. The charge per seat makes expansion impossible."),
    ("2026-11-11", "mid-market", "in-app", "Brightpath Legal", 950, 3, "Billing is confusing since the pricing change. The invoice does not match our plan cost."),
    ("2026-11-13", "smb", "survey", "Copper Cafe Group", 180, 2, "We may cancel over pricing. A loyal customer discount would keep us here."),
    ("2026-11-15", "enterprise", "support", "Northwind Retail", 4200, 2, "Sync fails again after the release. The integration error blocks store updates every time."),
    ("2026-11-17", "mid-market", "support", "Kite Financial", 1600, 2, "Slow loading and timeout errors during trading hours. Performance is frustrating the whole desk."),
    ("2026-11-19", "smb", "in-app", "Fern Studio", 120, 4, "The dashboard report looks beautiful and export is quick. Happy with reporting."),
    ("2026-11-21", "enterprise", "call", "Atlas Logistics", 5100, 3, "Mobile app improved on iOS. Android still feels slow for drivers."),
    ("2026-11-23", "mid-market", "survey", "Helios Health", 1400, 4, "Support response time improved and the agent solved our ticket the same day."),
    ("2026-11-25", "smb", "review", "Petal Bakery", 90, 3, "Offline mode for field teams would let us record deliveries in rural areas."),
    ("2026-11-27", "enterprise", "survey", "Meridian Bank", 6800, 3, "Analytics dashboard is strong. Scheduled metrics export is still our top reporting ask."),
    ("2026-11-29", "mid-market", "in-app", "Brightpath Legal", 950, 2, "Onboarding a second office took weeks. Setup and invite steps need a clearer checklist."),
]


def sample_json() -> str:
    rows = [
        {
            "id": f"sample-{index:02d}",
            "created_at": created,
            "segment": segment,
            "channel": channel,
            "account": account,
            "mrr": revenue,
            "rating": rating,
            "text": text,
        }
        for index, (created, segment, channel, account, revenue, rating, text) in enumerate(ROWS, 1)
    ]
    return json.dumps(rows, indent=2)
