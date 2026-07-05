// TierBadge — small colored pill that says which autonomy tier
// an agent (or a decision) is at. Three states, all auditable.

const TIER_META = {
  advisory: {
    label: "advisory",
    tone: "tier-advisory",
    desc: "Human must accept",
  },
  approve_first: {
    label: "approve-first",
    tone: "tier-approve",
    desc: "Human signs off",
  },
  autonomous: {
    label: "autonomous",
    tone: "tier-autonomous",
    desc: "AI decides; human can undo",
  },
};

export function TierBadge({ tier, withDesc = false }) {
  const m = TIER_META[tier] || TIER_META.advisory;
  return (
    <span className={`tier-badge ${m.tone}`} title={m.desc}>
      <span className="tier-dot" /> {m.label}
      {withDesc && <span className="tier-desc"> — {m.desc}</span>}
    </span>
  );
}
