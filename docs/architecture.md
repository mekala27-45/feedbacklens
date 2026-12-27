# Architecture

feedbacklens is a small pipeline with one direction of travel. Each stage
has a single job, and the report object is the only thing exports read.

```text
CSV / JSON / JSON lines
  -> ingest    alias matching, validation, refusal with every problem
  -> redact    contact and secret shapes removed before storage
  -> enrich    sentiment, urgency, seed themes, emergent clustering
  -> analyze   theme summaries, priority, trend, segment breakdowns
  -> export    text, Markdown, HTML, JSON from the same report
```

## Decisions

**Refuse, never guess.** A broken export row usually means the export
itself is wrong, and quietly dropping rows biases the result toward
whoever formatted their feedback neatly. Ingest collects every problem
and refuses the file, so the fix happens at the source.

**Redact before storage.** Quotes are the most useful part of the report
and the most dangerous. Redaction runs inside ingest, so no later stage
can leak an email, phone number, card, token, or signed link into an
export. Card numbers must pass the checksum before redaction, which keeps
order numbers readable.

**Seed themes plus discovery.** Pure clustering gives unstable theme
names week to week, and pure keyword lists miss new topics. Seed themes
keep the weekly report comparable, while TF-IDF leader clustering over
unmatched feedback surfaces new topics under a name taken from their top
terms. A cluster needs two similar items; a lone request stays unthemed
and visible.

**Scores with reasons.** Priority is a weighted blend, and blends invite
distrust. Every theme prints its top drivers, and every urgent item
prints the signals that fired. A product manager who disagrees with a
rank can see exactly which input to argue about.

**Revenue as weight, not forecast.** Revenue at risk sums monthly revenue
behind negative or urgent feedback. It answers "how much revenue is
talking about this problem", not "how much will churn". The wording in
exports keeps that distinction explicit.

**Deterministic output.** No randomness, no network, no clock reads in
scoring. The same export always produces byte identical JSON, which the
evaluation gates check directly.

## Tradeoffs

- Lexicon sentiment is transparent and fast, and weaker than a trained
  model on irony, slang, and long mixed reviews. The rating blend covers
  part of that gap when ratings exist.
- Monthly trend buckets suit quarterly planning. Weekly feedback programs
  would want smaller buckets; the period key is one function to change.
- Primary theme assignment keeps counts adding up to the item total.
  Secondary themes are recorded on the item for inspection but do not
  inflate theme counts.
