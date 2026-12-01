# Requirements

Problem framing, stakeholders, business questions, requirements register, scope and data inventory. Source of truth: the `Requirements` sheet of the model.

## A. Problem statement

Sales and partnership leads at an SME payments provider need to know, before merchant conversations in Q4 2026 and Q1 2027, how the RBA's removal of card surcharges (1 Oct 2026) and lower interchange caps change a small café's annual card cost and margin, so they can decide which merchants to approach first and how to explain the new pricing.

## B. Stakeholders

| Stakeholder | What they care about | Impact of the reform | Influence | Interest | Source | Decision this analysis supports |
|---|---|---|---|---|---|---|
| Payments provider sales & partnership leads (primary reader) | Win and keep SME merchants; explain pricing simply | Must re-explain pricing; 'zero-cost' plans that relied on surcharging stop working; new public fee data | High | High | S01 Ch.6, S03 s8.3 | Which merchants to prioritise; what to say; how to use transparency |
| Sydney café owner | Margin, simple pricing, fewer complaints at the till | Loses surcharge revenue if it surcharged; small interchange saving if passed on | Low | High | S03 s8.3 | Whether to raise prices, review plan or switch provider |
| Consumers | Final price, no surprise fees | No surcharge on designated cards; advertised prices may rise at surchargers | Low | Medium | S02, S03 s8.3 | None directly (context for merchant messaging) |
| Acquirers / PSPs | Margin, implementation cost, pass-through scrutiny | ~A$25m industry cost; must publish MSF and pass-through | Medium | High | S02, S03 Table 10 | Repricing and pass-through communication |
| Card networks and issuers | Interchange revenue, scheme fees | Issuer interchange revenue down ~A$660m a year | High | High | S03 s8.3 | Context only |
| RBA (Payments System Board) | Efficiency, competition, pass-through | Requires acquirer pass-through to be made public by 30 Jan 2027 and monitors it | High | High | S02, S01 Ch.6 | Context: regulatory pressure on full pass-through |

## C. Business questions

| ID | Question | Answered in |
|---|---|---|
| Q0 | After surcharges end, how do an illustrative Sydney café's card costs and profit change, and how should a payments provider respond? | Memo, Model |
| Q1 | How much does annual card cost (net of surcharge previously collected) change before vs after the reform? | Model s3-4, Scenarios |
| Q2 | How sensitive is the result to turnover, card share, debit/credit/foreign mix and interchange pass-through? | Scenarios, Sensitivity |
| Q3 | What price rise keeps the café's profit unchanged? | Model B34, Scenarios col Q |
| Q4 | Which merchants should a provider approach first, and with what message? | Memo, User_Stories |

## D. Requirements register

| REQ ID | Requirement | Type | Priority | Question | Source | Acceptance criteria | Status / evidence |
|---|---|---|---|---|---|---|---|
| REQ-01 | Calculate the café's annual net card cost (MSF less surcharge collected) before and after the reform, and the change | Functional | Must | Q1 | S00 s2, s5.1 | Model shows before, after and change; changing any yellow Input updates every output with no manual step | Done: Model rows 24-31 |
| REQ-02 | Run exactly 27 core scenarios (3 turnover x 3 card share x 3 pass-through) | Functional | Must | Q2 | S00 s5.1 | Scenarios has 27 rows, each with a unique key; results match the SQL engine (sql/05) to the cent | Done: Scenarios A5:R31; check in Decision_Log |
| REQ-03 | Show the effect of each parameter from low to high (tornado) | Functional | Must | Q2 | S00 s5.1 | 11 parameters ranked by swing; chart updates with Inputs | Done: Sensitivity |
| REQ-04 | Calculate the price rise that keeps profit unchanged | Functional | Must | Q3 | S00 s2 | Formula allows for MSF on the extra card revenue; shown for base and all 27 scenarios | Done: Model B34, Scenarios Q |
| REQ-05 | Use RBA caps, dates and fee data with a source and location for every figure; label every other input as an assumption | Data | Must | All | S00 s3.2, s10 | Every Input has an evidence class and Source ID; Figure_Register has location and effective date for each RBA figure | Done: Inputs H, Figure_Register |
| REQ-06 | Derive card mix, foreign-card share and effective interchange rates from RBA statistics with SQL | Data | Must | Q2 | S00 s5.2 | SQL reruns from raw CSV; uses at least one JOIN, GROUP BY and window function; outputs exported to CSV | Done: sql/01-06, RBA_data |
| REQ-07 | Cross-check the bottom-up interchange saving against the RBA's national estimate | Non-functional | Should | Q1 | S02 | Bottom-up estimate within +/-25% of the RBA's ~A$910m a year, with the gap explained | Done: RBA_data validation (A$1.07bn upper bound, +18%) |
| REQ-08 | Provide dashboard-ready data for Tableau Public and Power BI | Non-functional | Must | Q2 | S00 s5.3, s5.4 | Tidy CSV with one row per scenario and one row per month; build steps documented | Done: dashboards/ folder |
| REQ-09 | One-page memo with one-line answer, three numbers, three recommendations, limitations | Business | Must | Q0, Q4 | S00 s5.5 | Fits one A4 page; every number traceable to Model or RBA_data | Done: Memo |
| REQ-10 | Five user stories with acceptance criteria for a merchant card-cost calculator | Business | Must | Q4 | S00 s5.6 | 5 stories in As a / I want / so that form, each with testable Given/When/Then criteria | Done: User_Stories |

## E. Scope

| In scope | Out of scope |
|---|---|
| Illustrative small Sydney café, card-present sales, single-rate plan | Merchant-specific pricing quotes or any KPay internal data |
| eftpos, Mastercard and Visa (designated networks); domestic and foreign-issued cards | American Express, BNPL, mobile-wallet fees (RBA's next review, mid-2026) |
| Annual steady state with all caps in force; 27 scenarios + sensitivity | Customer behaviour change (cash shift, demand response to price rises) |
| Recommendations for sales, partnership and onboarding teams | Legal advice on pricing displays (ACCC guidance applies) |

## F. Assumptions and constraints

- Public data only; no figure is invented. Model inputs without a published source are labelled ASSUMPTION on Inputs and tested in Sensitivity.
- The café is on a single-rate plan (81% of small merchants are on single-rate or blended plans, S01 Ch.6); pass-through of interchange cuts depends on the provider.
- Surcharge revenue is lost after 1 Oct 2026 unless prices change; the café is assumed to keep volumes when it raises prices.
- Interchange 'before' = Sep-2026 quarter network averages (first C12 release), the last full quarter before the new caps.

## G. Data inventory

| Sheet | Grain (one row =) | Frequency | First | Latest | Main units | Why it matters | Source |
|---|---|---|---|---|---|---|---|
| raw_C1.1_credit | Month, all series as columns | Monthly | 1985-01 | 2026-09 | '000 / A$m | Credit purchases and credit value acquired in Australia incl. foreign-issued cards: card mix | S08 |
| raw_C2.1_debit | Month, all series as columns | Monthly | 1994-05 | 2026-09 | million / A$m | Debit purchases and debit value acquired in Australia incl. foreign-issued cards: card mix | S09 |
| raw_C3_merchant_fees | Quarter, card type as columns | Quarterly | 2003-03 | 2026-09 | % of value | Average MSF by card type: context and trend | S10 |
| raw_C10_acquirer_MSF | Quarter x large acquirer | Quarterly | 2026-09 | 2026-09 | % of value | MSF by merchant size (small/medium) per acquirer: small-café benchmark and spread | S11 |
| raw_C12_IF_Visa | Quarter, series as columns | Quarterly | 2026-09 | 2026-09 | A$'000 / '000 | Interchange fees, value and number by card type and channel: effective rates | S12 |
| raw_C12_IF_Mastercard | Quarter, series as columns | Quarterly | 2026-09 | 2026-09 | A$'000 / '000 | As above for Mastercard | S13 |
| raw_C12_IF_eftpos | Quarter, series as columns | Quarterly | 2026-09 | 2026-09 | A$'000 / '000 | As above for eftpos (debit only) | S14 |
