# Process flows: merchant card payment, as-is vs to-be

Steps marked * change after the reform. Diagrams render on GitHub (Mermaid).

## As-is (to 30 Sep 2026)

```mermaid
flowchart LR
    A[Customer taps card] --> B[Café POS adds 1-1.5% surcharge]
    B --> C[Acquirer charges MSF<br/>single-rate plan ~1.4%]
    C --> D[Interchange to card issuer<br/>credit cap 0.8%, debit 0.2%<br/>foreign cards uncapped]
    C --> E[Monthly statement:<br/>total fees, little detail]
    E --> F[Café owner questions fees<br/>or surcharge rules]
```

## To-be (from 1 Oct 2026; foreign cap and statements from 1 Apr 2027)

```mermaid
flowchart LR
    A[Customer taps card] --> B[*One all-in price<br/>no surcharge on eftpos, Mastercard, Visa]
    B --> C[*Acquirer MSF should fall<br/>if the saving is passed on]
    C --> D[*Interchange caps: credit 0.3%<br/>debit 8c or 0.16%, foreign 1.0%]
    C --> E[*Statement shows domestic vs foreign,<br/>card-present vs online]
    G[*Public data: acquirer MSF by 30 Oct 2026,<br/>pass-through by 30 Jan 2027] --> H
    E --> H[*Café compares its plan<br/>and reprices menu]
    H --> I[Provider touchpoints:<br/>cost calculator, plan review,<br/>statement explainer]
```

## Step table

| Step | Actor | As-is (to 30 Sep 2026) | To-be (from 1 Oct 2026 / 1 Apr 2027) | Sales / onboarding touchpoint |
|---|---|---|---|---|
| 1 | Customer | Sees menu price; may face a 1-1.5% card surcharge at the till | * Sees one all-in price; no surcharge on eftpos, Mastercard, Visa |  |
| 2 | Café POS / terminal | Adds surcharge (often same rate for all cards) | * Surcharge function switched off; optional discount for preferred methods | Onboarding: terminal settings check |
| 3 | Acquirer / PSP | Charges MSF; single-rate plan blends debit, credit, foreign | * Interchange caps lower (domestic 1 Oct 2026, foreign 1 Apr 2027); MSF should fall if passed on | Sales: proactive repricing call |
| 4 | Monthly statement | Total fees, limited breakdown | * Breakdown domestic vs foreign and CP vs CNP (from 1 Apr 2027) | Onboarding: statement explainer (US-05) |
| 5 | Public data | No acquirer-level fee data | * Large acquirers publish small-merchant MSF from 30 Oct 2026 and the RBA republishes it in table C10; pass-through from 30 Jan 2027 | Sales: benchmark comparison (US-02) |
| 6 | Café owner query | Calls provider about fees or surcharge rules | * Calls about price changes and whether savings were passed on | Sales: cost calculator (US-01, US-03) |
