# Product Requirements Document (PRD v2) — RootSkew

## 1. User Roles & Personas

We define 4 primary roles that interact with the RootSkew Industrial Intelligence Layer:

| Role | Core Objective | Key Pain Point | RootSkew Surface |
| :--- | :--- | :--- | :--- |
| **Support Agent** | Triage and resolve inbound complaints fast. | High volume, manual tag errors, repeat dispatches. | Triage Console |
| **Field Technician** | Resolve the failure on the first visit. | Arriving without parts, wrong diagnosis. | Mobile Pre-Visit Brief |
| **Quality Engineer** | Detect fleet-wide defect batches early. | Late supplier tracking, siloed ticket spreadsheets. | Defect Cluster Explorer |
| **Executive / CFO** | Minimize warranty leakage and cost of quality. | Opaque warranty payouts, service cost margin drain. | Cost-of-Quality Console |

---

## 2. User Journeys (Numbered Stories)

### Journey 1: Support Agent (Inbound Triage)
1. Customer sends an email: *"Washing machine is making loud banging noise during spin cycle."*
2. RootSkew ingests the text, extracts the product (`Washing Machine`), component (`Drum Bearing`), and symptom (`Banging Noise`).
3. RootSkew automatically classifies the ticket as `Medium` severity (using the XGBoost model).
4. The system checks the database, finds the customer's purchase history, and auto-checks the warranty policy.
5. The Support Agent reviews the pre-populated ticket and clicks "Confirm Triage & Dispatch."

### Journey 2: Field Service Technician (First-Time-Fix)
1. Technician is dispatched to a job and opens their mobile brief on the way.
2. They see the predicted diagnosis: `94% probability: Drum Bearing Friction`.
3. They see the evidence: `12 other identical models in the same region had this issue last month`.
4. They see the recommended checklist: `Bring Part SKU-994, requires 10mm socket wrench`.
5. They perform the fix, mark the repair as `Successful` on their mobile device, and submit the outcome back to enrich the Failure Graph.

### Journey 3: Quality Engineer (Defect Spike Investigation)
1. A weekly background job runs the Isolation Forest model on daily ticket counts.
2. The model flags an anomaly: `AC compressor failures are 3.5x higher than baseline`.
3. The Quality Engineer receives an alert and opens the Defect Cluster Explorer.
4. They view the semantic text cluster (DBSCAN + Sentence Transformers) and read the Claude-generated root-cause summary: *"Batch B-204 compressors manufactured in March have a faulty thermal regulator."*
5. They quarantine the remaining Batch B-204 inventory and notify the supplier.

### Journey 4: Executive / CFO (Warranty Leakage Audit)
1. The Executive opens the Cost-of-Quality Console.
2. They type in plain English: *"How much warranty leakage did we have last month on model SmartTV?"*
3. The Copilot queries the database and answers: *"Estimated leakage is $42,500 due to claims approved for out-of-warranty screen fractures."*
4. The Executive downloads a generated PDF PDF summary and updates the auto-reconciliation thresholds.

---

## 3. AI Decision List & Autonomy Tiers

RootSkew defines clear levels of agentic authorization. Every decision is logged in an immutable `action_ledger` with override tracking.

```
       [ ADVISORY ]  --> Technician Copilot (Provides diagnostic check & repair steps)
            ↓
     [ APPROVE-FIRST ] --> Warranty Agent / Scheduler (Proposes decisions; human signs off)
            ↓
      [ AUTONOMOUS ]  --> Support Triage (Auto-classifies severity & tags metadata)
```

| Decision Area | Output / Action | Autonomy Tier | Override Trigger |
| :--- | :--- | :--- | :--- |
| **Severity Triage** | Predict Low/Medium/Critical classification. | **Autonomous** | If confidence score is < 85%, route to Support Agent queue. |
| **Diagnostic Checklist** | Recommend repair steps & parts to technician. | **Advisory Only** | Technician marks step as "not relevant" or "incorrect." |
| **Warranty Validation** | Approve or Deny a parts claim payout. | **Approve-First** | Any claim > $500 requires manager review; audit logs save the rationale. |
| **Anomaly Case Open** | Trigger a Quality Alert cluster investigation. | **Autonomous** | Quality Engineer can dismiss the alert as "false positive." |
| **Customer Communications** | Draft follow-up emails for status updates. | **Autonomous** | Auto-sends if template confidence matches > 90%. |

---

## 4. Screen Layout Wireframes

### Screen 1: Support Triage Console
```
+-----------------------------------------------------------------------------+
|  [RootSkew] Support Console                  [Active Agent: Support Bot]   |
+-----------------------------------------------------------------------------+
| Inbound Ticket Queue           | Selected Ticket: TKT-4921                  |
| 1. [Med] Drum noise - washer   | Customer: Jane Doe   Model: WM-Ultra (2025) |
| 2. [Low] Remote not pairing    | ------------------------------------------- |
| 3. [Crit] Smoke from AC (NEW)  | Text: "My washer is shaking violently and  |
|                                | making a loud grinding sound on spin."      |
|                                | ------------------------------------------- |
|                                | AI Extracted Metadata (Confidence: 94%):   |
|                                | - Component: [ Drum Assembly ]              |
|                                | - Severity:  [ Medium (XGBoost) ]           |
|                                | - Action:    [ Dispatch Tech + Part SKU-83] |
|                                |                                             |
|                                | [ Approve & Dispatch ]   [ Override Fields ]|
+-----------------------------------------------------------------------------+
```

### Screen 2: Mobile Pre-Visit Brief (Technician Card)
```
+-------------------------------------------------------------+
|  RootSkew Tech                                  Job: WM-492 |
+-------------------------------------------------------------+
| Location: 123 Main St, Springfield                          |
| Asset: Washer Model WM-Ultra (Purchased: 8 months ago)      |
| ----------------------------------------------------------- |
| Predicted Failure: Drum Bearing Friction (94% Probability)  |
|                                                             |
| Recommended Tooling & Parts:                                |
| [x] Part: Drum Bearing Assembly (SKU-83) - IN STOCK DEPOT A |
| [x] Tool: 10mm Hex Socket Wrench                            |
|                                                             |
| Similar Fleet Repairs:                                      |
| - TKT-382 (92% match): "Replaced drum bearing, resolved."   |
| - TKT-119 (88% match): "Bearing swapped, resolved."         |
| ----------------------------------------------------------- |
|  [ Launch Repair Checklist ]    [ Report Different Issue ]  |
+-------------------------------------------------------------+
```

### Screen 3: Defect Cluster Explorer (Quality Portal)
```
+-----------------------------------------------------------------------------+
|  RootSkew Quality Portal                                                    |
+-----------------------------------------------------------------------------+
| Active Anomalies (Isolation Forest)   | Defect Cluster Map (t-SNE Embeddings) |
| - AC Compressor Spike [Critical]      |   .  .   (Cluster 1: Compressor)     |
| - TV Backlight Failures [Low]         |  . * .                               |
| ------------------------------------- |         .  .  (Cluster 2: Backlight) |
| Selected: AC Compressor Spike         |        . * .                         |
| - Time Range: May 12 - May 16         | -----------------------------------  |
| - Total Tickets in Spike: 247         | Claude Cluster Analysis Summary:     |
| - Planted Batch Correlation: B-204    | "A 3.5x volume spike in compressor   |
|                                       | noise is isolated to supplier Lot    |
|                                       | B-204 coil thickness calibration."  |
|                                       | [ Export RCA Report ]                |
+-----------------------------------------------------------------------------+
```

### Screen 4: Executive Cost-of-Quality Q&A Console
```
+-----------------------------------------------------------------------------+
|  RootSkew Exec Console                                                      |
+-----------------------------------------------------------------------------+
| Cost of Quality P&L: $2.4M      | Warranty Leakage Caught: $182,500         |
| Active Copilot Q&A:                                                        |
| +-------------------------------------------------------------------------+ |
| | Ask anything: "Which supplier components caused the most warranty cost?"| |
| +-------------------------------------------------------------------------+ |
|                                                                             |
| AI Copilot Response (Citing Evidence):                                      |
| "Supplier Acme Corp parts caused $120,400 in warranty claims last month.    |
| 82% of these claims were linked to Compressor Coil failures in Batch B-204  |
| as reported by Cluster 1 Quality Logs. [Click to see 247 tickets]"         |
+-----------------------------------------------------------------------------+
```

---

## 5. Non-Goals for V2 (Out of Scope)
* **Real-time IoT Telemetry Ingestion**: No sensor streams; data is batched from CSV service ticket uploads.
* **Native Mobile Apps**: All technician consoles are designed as responsive mobile web interfaces.
* **Parts Marketplace Integration**: No automatic parts purchasing from external supplier portals.
