# feedbacklens

Customer feedback analysis in Python with no dependencies beyond the
standard library. Themes, sentiment, urgency, segment and revenue impact,
and trend, ranked into one priority list with quotes behind every rank.

Live demo: https://mekala27-45.github.io/feedbacklens/

Feedback exports are easy to collect and hard to act on. A spreadsheet of
400 comments hides which problem is rising, which segment is hurting, and
how much monthly revenue sits behind the angriest quotes. feedbacklens
reads the export and answers those questions directly, offline, with the
scoring shown rather than hidden.

## Quick start

```bash
PYTHONPATH=src python -m feedbacklens demo
PYTHONPATH=src python -m feedbacklens eval
PYTHONPATH=src python -m feedbacklens analyze examples/feedback.csv
PYTHONPATH=src python -m feedbacklens analyze examples/feedback.json --format markdown
PYTHONPATH=src python -m feedbacklens analyze feedback.csv --out out
```

`--format` accepts `text`, `markdown`, `html`, and `json`. `--out` writes
`report.md`, `report.html`, and `report.json`. Exit codes: 0 success,
1 evaluation failure, 2 refused input with every problem listed.

## Input

CSV, a JSON list, or JSON lines. Column names are matched through aliases,
so exports from common survey and support systems work without renaming.

| Field | Accepted names | Notes |
| --- | --- | --- |
| text | text, comment, feedback, body, message, verbatim, review | required |
| created | created, created_at, date, timestamp, submitted_at | enables trend |
| segment | segment, plan, tier, customer_segment | lowercased |
| channel | channel, source, origin | lowercased |
| account | account, company, customer | counted per theme |
| monthly revenue | monthly_revenue, mrr, revenue, account_value | finite dollars per month |
| annual revenue | arr | divided by 12 when no monthly amount is supplied |
| rating | rating, score, stars, csat | 1 to 5 |
| votes | votes, upvotes, count | positive whole numbers |
| id | id, item_id, feedback_id | duplicates refused |

Invalid rows refuse the whole file with every problem listed at once:
missing text, unreadable dates, negative revenue, ratings outside 1 to 5,
duplicate ids. A silently dropped row is exactly the customer a product
team needed to hear from.

## How it works

- Redaction runs on feedback, account, segment, channel and ID fields.
  Pattern matches include email addresses, phone numbers, tokens and links.
  Duplicate checks use the original IDs. IDs with matches receive unique
  row labels in the report. Review exports before sharing because pattern
  matching can miss personal information.
- Ten seed themes cover the areas product teams track weekly: pricing,
  onboarding, performance, reliability, integrations, reporting, support,
  usability, mobile, and security. Each item keeps a primary theme plus
  close secondary themes.
- Feedback matching no seed theme goes through TF-IDF leader clustering.
  A repeated new topic surfaces as an emerging theme named from its top
  terms instead of disappearing into an other bucket. Items that cluster
  with nothing stay visible as unthemed.
- Sentiment is a lexicon score with negation, intensifier, and dampener
  handling, blended with the star rating when one is present.
- Urgency scores churn wording, outage and data loss, blocked work,
  security and compliance pressure, repeated failure, and executive
  escalation, plus negative sentiment and low ratings. Every urgent item
  lists its reasons.
- Revenue at risk sums monthly revenue behind negative or urgent items,
  per theme, per segment, and overall. It is revenue represented by the
  feedback, not a churn forecast, and the report says so.
- Trend compares theme share between the last two monthly periods.
  A theme gaining at least 8 points of share is flagged emerging.
- Priority blends five named parts: volume 25, customer pain 25, urgency
  20, revenue weight 20, rising trend 10. Each theme names its top drivers
  and a concrete next action, so the ranking can be argued with.

## Sample result

The planted sample spans September to November 2026: 40 items, pricing
complaints rising in the last month, reliability carrying the urgent
enterprise accounts, reporting earning praise, and three offline mode
requests matching no seed theme.

```text
feedbacklens report: 40 items, 2026-09-03 to 2026-11-29
mean sentiment -0.16, urgent 6, revenue at risk $64,150 of $93,410 monthly

   64.1  pricing        9 items (22%), sentiment -0.49, urgent 33%, at risk $20,540, trend +25%
   53.4  reliability    4 items (10%), sentiment -0.66, urgent 75%, at risk $16,000, trend +6%
   30.7  performance    3 items (8%), sentiment -0.58, urgent 0%, at risk $7,400, trend -1%
   28.3  reporting      8 items (20%), sentiment +0.40, urgent 0%, at risk $4,200, trend -2%
    8.7  emerging: offline mode  3 items (8%), discovered by clustering
```

## Verification

- 23 unit tests cover ingest aliases and refusals, redaction shapes,
  theme classification, emergent discovery, sentiment and urgency scoring,
  report ordering, export safety, and the command line.
- Evaluation runs 18 labeled gates: exact seed theme accuracy across
  10 labeled texts, exact sentiment labels including negation, urgency
  separation between churn risk and calm feedback, pricing ranking first
  with an emerging trend, emergent offline theme discovery, redaction of
  planted contact details in every export format, segment revenue risk,
  CSV and JSON lines ingest, 7 of 7 invalid inputs refused, and
  deterministic output.
- Continuous integration runs tests, evaluation, the demo, and example
  analysis on Python 3.11, 3.12, and 3.13.

## Limits

- Seed themes are English keyword sets. Sarcasm, domain slang, and other
  languages need lexicon work before the scores mean much.
- Sentiment is lexicon based. It reads plain product feedback well and
  will miss irony and long mixed reviews.
- Revenue at risk counts revenue represented by negative or urgent
  feedback. One account writing five times counts five times, so read it
  as exposure weight, not as a forecast.
- Emergent clusters need at least two similar items. A single important
  request stays unthemed and visible rather than forced into a theme.

## Roadmap

- Per account deduplication option for revenue weighting.
- Custom seed theme definitions from a config file.
- Period comparison across quarters as well as months.
- Quote selection that balances urgency with representativeness.
