# Ocean Freight Data Sources — Coverage vs Row 8 Fields

**Reference:** Row 8 of `Freight Summary - Submission to Exp & Imp.xlsx`  
(SITC CONTAINER LINES, Dalian → Laemchabang, transship via Qingdao)

---

## The 13 Data Fields That Need Sourcing

From row 8, excluding config fields (POL/POD names) and fixed constants:

| # | Column | Field | Row 8 value |
|---|---|---|---|
| 1 | J | Carrier name | SITC CONTAINER LINES |
| 2 | N | New Selling rate 20ft (USD) | 650 |
| 3 | O | New Selling rate 40ft (USD) | 1,055 |
| 4 | P | Freight condition / surcharge terms | Subject to EFS |
| 5 | Q | Transit days | 18 |
| 6 | R | Weekly sailing frequency | 1 |
| 7 | S | Transhipment port | Qingdao |
| 8 | T | Actual vessel / service provider | SITC |
| 9 | U | CY cutoff day | Wednesday |
| 10 | V | Day of ETD from POL | Friday |
| 11 | X | ETA day at inland/POD | Tuesday |
| 12 | Y + Z | Demurrage + Detention free days at POL (separate) | 3 days DEM / 7 days DET |
| 13 | AD | Combined DEM+DET free days at POD | 14 days |

---

## Platform Coverage Table

**Legend:** ✅ Full coverage · 🟡 Partial · ❌ Not available

| Platform | Cost | API | 1 Carrier | 2–3 Rates | 4 Surcharge | 5–11 Schedule | 12–13 D&D |
|---|---|---|---|---|---|---|---|
| **Carrier direct portals** | Free | Partial | ✅ own only | ✅ own only | ✅ own only | ✅ own only | ✅ own only |
| **SeaRates** | Freemium | ✅ | ✅ | ✅ | 🟡 | ✅ | ✅ |
| **Freightify** | Paid | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **Magaya** | Paid | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **ShippingRates.org** | Freemium | ✅ | ✅ | 🟡 | 🟡 | 🟡 | ✅ |
| **Freightos** | Freemium | ✅ | ✅ | ✅ | ✅ | 🟡 | ❌ |
| **INTTRA / e2open** | Paid | ✅ | ✅ | ✅ | 🟡 | ✅ | ❌ |
| **FreightAmigo** | Freemium | Partial | ✅ | ✅ | ✅ | ✅ | 🟡 |
| **Xeneta** | Paid | ✅ | ✅ | ✅ | 🟡 | ✅ | ❌ |
| **GoComet** | Freemium | Partial | ✅ | 🟡 | 🟡 | ✅ | 🟡 |
| **Linescape** | Paid | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ |
| **Flexport** | Freemium | Partial | ✅ | ✅ | ✅ | 🟡 | 🟡 |
| **iContainers** | Free search | Partial | ✅ | ✅ | ✅ | 🟡 | ❌ |
| **Drewry WCI** | Freemium | ❌ | ❌ | 🟡 index | 🟡 | ❌ | ❌ |
| **Portcast** | Paid | ✅ | ✅ | ❌ | ❌ | 🟡 ETA only | ❌ |
| **Cargorates.ai** | Paid | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 |
| **FreightPulse** | Freemium | ✅ | 🟡 12 lines | ❌ wrong routes | ❌ | ❌ | ❌ |

---

## Field-by-Field Best Source

### Fields 1–4: Carrier + Rates + Surcharges

**What's needed:** Which carriers operate route, their 20ft/40ft all-in rate, surcharge clauses (EFS/BAF/PSS)

| Source | Free? | Notes |
|---|---|---|
| **Carrier direct portals** (Maersk, CMA CGM, ONE, Evergreen, etc.) | ✅ Free (registration needed) | Most accurate — straight from the source. Must visit each carrier separately. |
| **Freightos** (freightos.com) | ✅ Freemium | Compare multiple carriers in one search. Surcharge breakdowns shown. |
| **iContainers** (icontainers.com) | ✅ Free to search | 250,000+ rates, no registration for rate lookup. |
| **SeaRates** (searates.com) | ✅ Freemium | Rates + surcharges + schedules in one platform. API available. |
| **FreightAmigo** (freightamigo.com) | ✅ Freemium | HK-based, strong CN→SE Asia / CN→IN coverage. Shows surcharge breakdown. |
| **Xeneta** | 💰 Paid | Best for benchmark/contracted rate analytics. Not for spot quotes. |
| **Freightify** | 💰 Paid | B2B SaaS for freight forwarders — deepest rate management including surcharges. |

> **Gap for our routes (CN→TH, CN→ID, CN→IN, CN→ZA):** Freightos, SeaRates, and carrier portals cover all these lanes. FreightPulse does **not** — its rate data covers only SHA→LA, SHA→ROT, SHA→NYC, ROT→NYC, BUS→LA.

---

### Fields 5–11: Schedule Data (Transit, Frequency, Transhipment, Vessel, CY Cutoff, ETD, ETA)

**What's needed:** How many days, how often, via where, which vessel, when cargo must be at CY, vessel departure day, arrival day

| Source | Free? | Notes |
|---|---|---|
| **GoComet Sailing Schedule** (gocomet.com/sailing-schedule) | ✅ Free (no login) | Shows Maersk/MSC/CMA CGM/COSCO/ONE/Evergreen/Yang Ming/Hapag-Lloyd. ETD, ETA, frequency, vessel name. |
| **Carrier direct portals** | ✅ Free | Most complete per-carrier schedule. CY cutoff dates, vessel names, service codes. |
| **FreightAmigo** (freightamigo.com) | ✅ Freemium | Explicitly shows CY cutoff date + vessel name in sailing schedule (8-week window). |
| **SeaRates** | ✅ Freemium | Full schedule: ETD, ETA, transit days, frequency, transhipment ports, vessel name. |
| **INTTRA / e2open** | 💰 Paid | Industry-standard multi-carrier schedule dataset (broadest coverage, 150+ carriers). |
| **Linescape** | 💰 Paid | Pure schedule specialist — 150 carriers, 6,000+ port pairs. Used as data backbone by Xeneta. Best-in-class for fields 5–11. |
| **Portcast** | 💰 Paid | Predictive ETA focus. Asia-headquartered (Singapore). Strong on CN→TH/ID routes. |

---

### Fields 12–13: Demurrage & Detention Free Days (per carrier, at POL and POD)

**What's needed:** How many free days before demurrage/detention charges start at origin and destination, for each specific carrier

| Source | Free? | Notes |
|---|---|---|
| **ShippingRates.org** | ✅ Freemium (25 req/month free) | Best independent D&D platform. Official carrier PDFs as source. 13,095+ tariff records. 8 carriers: MSC, Maersk, CMA CGM, COSCO, Hapag-Lloyd, ONE, Evergreen, ZIM. API available. |
| **Carrier direct portals** | ✅ Free | Most accurate, per-carrier truth. Links: |
| | | CMA CGM: cma-cgm.com/ebusiness/tariffs/demurrage-detention |
| | | ONE: one-line.com (D&D Rates page) |
| | | Maersk: maersk.com (Local Charges per trade lane) |
| | | Hapag-Lloyd: hapag-lloyd.com/en/online-business/quotation |
| **SeaRates Demurrage Calculator** | ✅ Freemium | Calculates total D&D cost. Shows free days per carrier. Web UI + API. |
| **Freightify RMS V2** | 💰 Paid | D&D auto-added to FCL quotes in rate management workflow. B2B forwarder platform. |
| **Magaya** | 💰 Paid | D&D charges can be added to FCL quotes. 54,000+ surcharge values including D&D data. |

> **Critical gap:** DIMERCO, NNR, KWE, SITC, OOCL, RCL, MOL Logistics, KMTC — the freight forwarders dominant in the Excel — have **no D&D data on any aggregator**. D&D free days for these must be obtained directly from the forwarder/carrier during quote negotiation.

---

## Summary: Free vs Paid, by Field Group

| Field group | Best free option | Best paid option |
|---|---|---|
| Carrier list per route | GoComet sailing schedule (free) / carrier portals | Freightify / INTTRA |
| 20ft/40ft spot rates | Freightos or iContainers (free search) | Xeneta (benchmarks) |
| Surcharge details | Carrier portals (free, own tariff) | Magaya (54,000+ surcharge records) |
| Transit days | GoComet / SeaRates (freemium) | Linescape (specialist) |
| Sailing frequency | GoComet / SeaRates (freemium) | INTTRA / Linescape |
| Transhipment port | SeaRates / carrier portals | Linescape |
| Vessel / service name | FreightAmigo / carrier portals | Linescape |
| CY cutoff day | FreightAmigo / carrier portals | INTTRA |
| ETD day of week | SeaRates / GoComet / carrier portals | Linescape |
| ETA / inland arrival | SeaRates / GoComet | Portcast (predictive) |
| Demurrage free days | ShippingRates.org (25/month free) / carrier portals | Magaya / ShippingRates.org paid |
| Detention free days | ShippingRates.org / carrier portals | Magaya |
| Combined DEM+DET | SeaRates D&D calculator / carrier portals | Magaya |

---

## Practical Recommendation

**Minimum free stack to fill all 13 fields:**

```
Rates + surcharges    → Freightos (freightos.com) — free rate search
Schedule data         → GoComet sailing schedule (free, no login)
                        + FreightAmigo for CY cutoff visibility
D&D free days         → ShippingRates.org (25 free API calls/month)
                        + Carrier portals for forwarders not in aggregators
```

**If budget allows — single platform closest to all 13 fields:**

```
SeaRates (searates.com) — freemium
  Covers: rates, surcharges, transit days, frequency, transhipment,
          vessel name, ETD, ETA, demurrage calculator
  Gaps:   CY cutoff day (partial), forwarder D&D (not aggregated)
```

**For full automation via API:**

```
Freightify API    → fields 1–11 (rates + schedule, FCL-focused)
ShippingRates.org → fields 12–13 (D&D, 8 major carriers)
Carrier portals   → fields 12–13 for forwarders not in ShippingRates.org
```

---

## What No Platform Can Automate

These fields require **direct contact with the carrier/forwarder** regardless of platform:

- **D&D free days for freight forwarders** (DIMERCO, NNR, KWE, MOL Logistics, SITC, KMTC, RCL) — aggregators only cover major shipping lines
- **Contract-specific surcharge clauses** — "EFS included in rate" vs "EFS separate" is a negotiated term, not a market data field
- **Final Nominated Carrier (col K)** — human procurement decision
- **TTAP / Importer / Exporter comments** — internal stakeholder feedback

---

*Sources: freightos.com, xeneta.com, searates.com, shippingrates.org, freightify.com, gocomet.com, freightamigo.com, icontainers.com, linescape.com, portcast.io, inttra.com, flexport.com, drewry.co.uk, cargorates.ai, magaya.com, webcargo.co, cma-cgm.com, maersk.com, one-line.com, hapag-lloyd.com*
