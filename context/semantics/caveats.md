# Caveats — data limitations the narration MUST disclose when relevant

- **Complaints are unverified.** NHTSA consumer complaints are self-reported and not
  confirmed defects. High complaint volume is a signal to investigate, not proof of a fault.
- **A spike is not a defect.** A z-score >= 3 says "unusual versus recent history." It can
  reflect a media event, a viral post, or seasonality — not only a real problem.
- **Ingestion lag.** The data has a lag; always read the `data_as_of` date. An answer about
  "this week" reflects the most recent ingest, which may trail the true present.
- **Catch counts are lower bounds.** The backtest only counts alerts that fired strictly
  before the recall within a 365-day window; a real early signal outside that window is not
  credited. It measures the method conservatively, on purpose.
- **Small-volume noise.** Low-volume (make, model, component) series have unstable
  statistics; the z-score std is floored at 1.0 to avoid false giant spikes, but very small
  counts should still be read cautiously.
- **Catalog is limited.** Only 8 makes and 9 models are in scope. Questions about other
  vehicles cannot be answered from this data.
