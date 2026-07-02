/** NHTSA sample inbox / cluster seeds — used when warehouse is legacy or offline. */

export const NHTSA_DEMO_CLUSTERS = [
  {
    product_sku: "Ford Explorer",
    product_name: "Ford Explorer",
    component: "Brake hose",
    region: "Northeast",
    severity: "Critical",
    ticket_count: 247,
    last_seen: "2021-03-02",
  },
  {
    product_sku: "Chevrolet Bolt EV",
    product_name: "Chevrolet Bolt EV",
    component: "Battery thermal",
    region: "National",
    severity: "Critical",
    ticket_count: 612,
    last_seen: "2020-09-18",
  },
  {
    product_sku: "Honda Civic",
    product_name: "Honda Civic",
    component: "Fuel pump",
    region: "Midwest",
    severity: "High",
    ticket_count: 154,
    last_seen: "2021-04-10",
  },
];

export function buildNhtsaDemoTickets() {
  return NHTSA_DEMO_CLUSTERS.map((c, i) => ({
    id: `ODI-${(11458000 + i).toString()}`,
    severity: c.severity,
    product_name: c.product_name,
    component: c.component,
    region: c.region,
    age: `${(i + 1) * 2}d ago`,
    cluster: c,
  }));
}