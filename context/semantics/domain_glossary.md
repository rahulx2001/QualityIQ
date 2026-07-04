# Domain glossary

Plain-language meanings for the narration step. Not formulas — see `metric_definitions.md`
for those.

- **ODI number**: the NHTSA Office of Defects Investigation id for a single consumer
  complaint. The citable unit for complaints.
- **NHTSA campaign number** (recall id): the official recall identifier, e.g. `23V456000`
  — two year digits, a program letter (V = vehicle), six sequence digits. The citable unit
  for recalls.
- **Component**: the vehicle system a complaint or recall is about, in NHTSA's taxonomy
  (e.g. SERVICE BRAKES, AIR BAGS, STEERING). We use the primary (first-listed) component.
- **Spike / anomaly**: a week where a component's complaint volume is unusually high versus
  its own recent history (z-score >= 3). It is a *signal*, not a proven defect.
- **Lead time**: how many days before an official recall our system's earliest qualifying
  alert fired. Positive lead time is an early warning; we only count alerts that fired
  strictly before the recall.
- **Catch**: a recall the backtest matched to a prior alert. A **miss** is a recall with no
  qualifying prior alert.
- **Theme / cluster**: a group of complaints with similar wording, labeled by its most
  distinctive terms.
