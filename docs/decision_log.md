# Decision log

What was decided, why, and the evidence.

| Date | Decision | Why | Evidence |
|---|---|---|---|
| 2026-12-01 | Use RBA statistical tables C1.1, C2.1, C3, C10, C12 frozen as a snapshot | Reproducible numbers; tables published monthly/quarterly may be revised | raw_ sheets; data/raw |
| 2026-12-01 | Card mix from value acquired in Australia (12 months to Sep 2026): 59.7% debit, 37.1% credit, 3.2% foreign | Acquirer-side data includes foreign-issued cards, which a café accepts; replaces the brief's placeholder 60:35:5 | SQL 02; Figure F10 |
| 2026-12-01 | 'Before' interchange = Sep-2026 quarter network averages (C12), high case = old caps | Sourced and conservative; RBA says small merchants pay near caps, so the high case brackets the likely result | SQL 03; Inputs P09, P11, P13 |
| 2026-12-01 | Base café = A$500k, 90% card, single-rate 1.4% MSF, 1% prior surcharge, 50% pass-through | Mid values of the brief's grid; 81% of small merchants are on single-rate or blended plans | S00 s3.3; S01 Ch.6 |
| 2026-12-01 | Report results as an annual steady state with all caps in force | Simpler to explain; the foreign-card cap starts 6 months after the domestic caps | S03 Table 10 |
| 2026-12-01 | Cross-check bottom-up savings against the RBA's A$910m | Tests whether the rates and caps are applied correctly | RBA_data block 4: A$1.07bn upper bound (+18%) |
| 2026-12-01 | Verify Excel results against the SQL scenario engine | Two independent implementations of the same formulas catch formula errors | python/verify_workbook.py: 27/27 scenarios match to < A$0.01 |
| 2026-12-01 | Fee basis: all amounts exclude GST; the café's 1.4% plan is an MSF excluding GST, compared like for like with C10 | RBA MSF data are net of rebates and GST and exclude terminal hire; public provider list prices usually include GST | RBA merchant service fee data page; independent check 1 Dec 2026 |
| 2026-12-01 | Keep the A$1,688 headline and add a sensitivity: if the café's 1.4% includes GST, the plan-review saving is about A$1,115 (2.5 times A$442) | The recommendation holds either way; one fee basis keeps the model, dashboards and memo consistent | A$450,000 x (1.4%/1.1 - 1.025%) |
| 2026-12-01 | Date the fee transparency as acquirer disclosures from 30 Oct 2026 that the RBA republishes in table C10; give no RBA release date | The RBA pages checked on 1 Dec 2026 do not state when C10 was first released | RBA merchant service fee data page; Payments System Board media release, 19 Nov 2026 |
| 2026-12-01 | Leave out the fee on the surcharge itself (about A$63 a year; base case would be A$4,216) and say so in the limitations | Small next to the A$4,500 lost surcharge | Memo limitations |
