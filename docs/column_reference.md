# Freight Summary — Column Reference
**Source file:** `Freight Summary - Submission to Exp Imp.xlsx` · Sheet: `FCL V-V CIF`  
**Data range:** B2:AH329 · 33 active columns (A is blank spacer)  
**Row structure:** Row 2 = section headers · Row 3 = sub-column headers · Row 4+ = data

---

## Header layout (rows 2–3)

| Row 2 section | Columns covered |
|---|---|
| *(route identity)* | B · C · D · E · F · G · H · I · J · K |
| **Freight (All-in Rates)** | L · M · N · O · P |
| **Shipping Detail** | Q · R · S · T · U · V · W · X |
| **Free Time** | Y · Z · AA · AB · AC · AD |
| **Remarks / Comments** | AE · AF · AG · AH |

---

## Column-by-column detail

### A — *(empty)*
Blank spacer column. No data. Columns start from B.

---

### B — Port Of Loading
**Section:** Route identity  
**Populated:** First row of each route group only (merged visually over carrier rows).  
**Format:** `"Dalian (CN)"`, `"Nansha (CN)"`, `"Shanghai (CN)"`, etc.  
**Note:** Includes container type suffix in some cases (e.g., `"Shanghai (CN)\nGP / HC"`).

---

### C — Port Of Discharge
**Section:** Route identity  
**Populated:** First row of each route group only.  
**Format:** `"Laemchabang (TH)"`, `"Jakarta (ID)"`, `"Chennai (IN)"`, etc.  
**Note:** Defines the destination port. Combined with B, identifies the trade lane.

---

### D — Shipping Calendar Registration Control
**Section:** Route identity  
**Populated:** Empty in all data rows.  
**Purpose:** Control flag for the WisE shipping calendar system. Intended to hold a registration date or status marker indicating when the route was entered/approved in the scheduling system. Not filled in this submission.

---

### E — WisE Shipping Route ID
**Section:** Route identity  
**Populated:** One per carrier row (not every row; appears on nominated/active rows).  
**Format:** Internal code — `SRCNTH001`, `SRCNTH002`, `SRCNID003`, `SRIDCN001`, etc.  
**Structure:**
- `SR` = ShipRoute / WisE internal prefix
- `CN` / `ID` = origin country code
- `TH` / `ID` / `IN` / `ZA` = destination country code
- `001–009` = sequential route variant number

**Examples:**
| Code | Meaning |
|---|---|
| `SRCNTH001` | CN → TH, route variant 1 |
| `SRCNID003` | CN → ID, route variant 3 |
| `SRCNIN005` | CN → IN, route variant 5 |
| `SRCNZA002` | CN → ZA, route variant 2 |
| `SRIDCN001` | ID → CN, route variant 1 |

---

### F — WisE Shipping Route Description / Forecast Programme Name
**Section:** Route identity  
**Populated:** First row of each route group.  
**Format:** Free-text name for the shipping programme.  
**Examples:**
- `"C1 > TH MONTHLY SEA DAL-LCH"` — Customer 1, Thailand, monthly sea, Dalian–Laemchabang
- `"C2 > ID MONTHLY SEA"` — Customer 2, Indonesia, monthly sea
- `"GZ>IN Monthly Sea (For I1)"` — Guangzhou → India, customer I1
- `"CNHUANGPU>DURBAN SEA"` — Huangpu → Durban sea freight

---

### G — Forecast for 6 Months
**Section:** Route identity  
**Populated:** First row of each route group.  
**Format:** `"NNx20ft / NNx40ft"` — expected container volumes for the 6-month period.  
**Examples:**
- `"6x20ft / 21x40ft"` — 6 × 20ft and 21 × 40ft containers per month
- `"160x20ft / 130x40ft"` — high-volume route
- `"10x20ft / 330x40ft"` — 40ft-heavy route

**Purpose:** Used for carrier negotiation leverage and slot booking estimates.

---

### H — Port Of Loading (Row Reference)
**Section:** Route identity  
**Populated:** First row of each route group (same value as B).  
**Purpose:** Repeat of B to allow row-level filtering/lookup without relying on merged cells. Useful when exporting to systems that don't handle merged cells.

---

### I — Port Of Discharge (Row Reference)
**Section:** Route identity  
**Populated:** First row of each route group (same value as C).  
**Purpose:** Repeat of C for row-level reference. See H.

---

### J — Carriers
**Section:** Route identity  
**Populated:** Every carrier row.  
**Content:** Name of the freight forwarder or ocean carrier being evaluated for this row.  
**Examples:** `DIMERCO`, `NNR GLOBAL LOGISTICS`, `KWE`, `MAERSK`, `SITC CONTAINER LINES`, `WAN HAI LINES`, `OCEAN NETWORK EXPRESS`, `MOL LOGISTICS`, `RCL`, `KUEHNE + NAGEL`  
**Note:** Includes both direct ocean carriers and freight forwarders who bundle carrier + forwarding service.

---

### K — Final Nominated Carrier
**Section:** Route identity  
**Populated:** Selected/confirmed rows only (not all rows).  
**Content:** The carrier actually chosen for nomination on this route.  
**Examples:** `DIMERCO`, `RCL`, `SITC CONTAINER LINES`, `OCEAN NETWORK EXPRESS`, `EVERGREEN`, `NNR GLOBAL LOGISTICS`  
**Purpose:** Records the outcome of the carrier selection process. Blank = still under evaluation or not nominated.

---

### L — Current Selling (20ft)
**Section:** Freight (All-in Rates) — Current  
**Populated:** Route header rows (showing existing/previous contracted rate).  
**Format:** USD per container, numeric (e.g., `715`, `585`, `300`, `2210`).  
**Purpose:** Baseline for comparison — what is currently being charged or the most recent contract rate for 20ft containers.

---

### M — Current Selling (40ft)
**Section:** Freight (All-in Rates) — Current  
**Populated:** Route header rows.  
**Format:** USD per container, numeric (e.g., `855`, `1170`, `600`, `2860`).  
**Purpose:** Current contracted rate for 40ft / 40ft HC containers. Baseline reference.

---

### N — New Selling (20ft)
**Section:** Freight (All-in Rates) — New Proposal  
**Populated:** Individual carrier rows (each carrier's proposed rate).  
**Format:** USD per container. May include surcharge notation: `900`, `1100 + EFS`, `2800`, `-` (not offered).  
**Purpose:** Proposed new rate being submitted for the upcoming contract period for 20ft containers.

---

### O — New Selling (40ft)
**Section:** Freight (All-in Rates) — New Proposal  
**Populated:** Individual carrier rows.  
**Format:** Same as N but for 40ft. Examples: `1155`, `1200 + EFS`, `3400`, `-`.  
**Purpose:** Proposed new rate for 40ft containers.

---

### P — Freight Condition (Sales)
**Section:** Freight (All-in Rates)  
**Populated:** Individual carrier rows.  
**Content:** Surcharge terms, rate conditions, and exceptions applied to the quoted rate.  
**Common values:**
- `"Subject to Emergency Fuel Surcharge (EFS)"` — EFS applied on top of base rate
- `"OBS will be release in Jun 2026 and fixed from Jul 2026 to Dec 2026"` — OBS (Ocean BAF Surcharge) timing
- `"ONE will fix the BAF for 6months"` — carrier-specific BAF arrangement
- `"Others: EBS (Emergency Bunker Surcharge)..."` — additional surcharges
- `"Total charges subject to VAT 1%"` — tax note

---

### Q — Transit Day
**Section:** Shipping Detail  
**Format:** Integer (days). Examples: `4`, `5`, `9`, `11`, `14`, `18`, `23`, `29`.  
**Purpose:** Total transit time from POL to POD. Key metric for delivery planning.  
**Note:** For routes with multiple services (e.g., `"8 / 11"`), the carrier offers two service options with different transit times.

---

### R — Frequency Weekly
**Section:** Shipping Detail  
**Format:** Integer sailings per week: `1` or `2`.  
**Purpose:** How many departures per week the carrier offers on this route.  
**Note:** `2` = two weekly sailings, giving more flexibility for cargo booking.

---

### S — Transshipment Port
**Section:** Shipping Detail  
**Format:** Port name or `"-"` for direct service.  
**Examples:** `Singapore`, `Port Klang`, `Tanjung Pelepas`, `Qingdao`, `Busan`, `Hong Kong`, `Kaohsiung`, `Shanghai`, `Shekou`  
**Purpose:** Identifies where containers transfer between vessels. Direct service = faster; transshipment = may be cheaper but adds risk/time.

---

### T — Other's Vessel / Service Provider
**Section:** Shipping Detail  
**Content:** The actual ocean carrier or vessel/service operating the physical shipment (distinct from the freight forwarder in col J).  
**Examples:** `OOCL`, `MAERSK LINE`, `SITC`, `WAN HAI`, `ONE`, `RCL`, `COSCO / CNC`, `CMA CGM / COSCO`, `ONE / COSCO / OOCL`, `JSS`, `JINJIANG`  
**Purpose:** When col J is a forwarder (e.g., DIMERCO), col T identifies whose vessel actually carries the cargo. Relevant for carrier reliability assessment and D&D terms.

---

### U — CY Closed (Cargo Cutoff Day)
**Section:** Shipping Detail  
**Format:** Day of week abbreviation: `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat`, `Sun`.  
For two services: `"Fri / Tue"`, `"Mon / Fri"`.  
**Purpose:** Latest day cargo must arrive at Container Yard (CY) at origin port before cut-off for that sailing. Critical for shipping schedule planning.

---

### V — Day of ETD from Origin POL
**Section:** Shipping Detail  
**Format:** Day of week: `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat`, `Sun`. Or two per week: `"Thu / Sat"`.  
**Purpose:** Vessel departure day from Port Of Loading. Used to work backward from delivery deadline to set booking/production deadlines.

---

### W — Start Depart from Origin POL
**Section:** Shipping Detail  
**Format:** Always `0`.  
**Purpose:** Day-count reference baseline. POL departure = Day 0. All transit calculations count from this reference. POD arrival = Day Q (transit days).

---

### X — Duration from POD to Inland Point
**Section:** Shipping Detail  
**Format:** Day of week (arrival at POD or inland destination): `Mon`, `Tue`, `Wed`, `Thu`, `Fri`, `Sat`, `Sun`. Or two services: `"Wed / Fri"`.  
**Purpose:** Estimated day of the week cargo arrives at POD (or customer's inland point). Derived from ETD day + transit days. Used for delivery scheduling.

---

## Free Time section (Y – AD)

Free time = number of calendar days the carrier allows before demurrage/detention charges begin.

| Col | Type | Location | Meaning |
|---|---|---|---|
| **Y** | Demurrage | POL | Free days for container sitting at origin port before export |
| **Z** | Detention | POL | Free days for container use/return at origin |
| **AA** | Combined DEM+DET | POL | Total combined free days when carrier offers a pooled allowance at POL |
| **AB** | Demurrage | POD | Free days before demurrage charges at destination port |
| **AC** | Detention | POD | Free days for container use/return at destination |
| **AD** | Combined DEM+DET | POD | Total combined free days when carrier offers a pooled allowance at POD |

**Format:** Integer days. `"-"` = not offered / carrier does not specify.  
**Common values:**
- POL free time: 0–7 days demurrage, 7–10 days detention
- POD free time: 7–21 days demurrage or combined

**Examples from data:**
- `Y=3, Z=7, AA=-` → 3d demurrage + 7d detention separately at POL
- `AA=7` → 7d combined DEM+DET pool at POL
- `AD=14` → 14d combined free time at POD
- `AC=21` → 21d detention free at POD (generous allowance)

---

### AE — Remarks
**Section:** Comments  
**Content:** Two types of content appear here:
1. **Short internal codes:** `"TPI"`, `"ASA"` — internal traffic lane or team identifiers
2. **Carrier service agreement strings:** Full OBS/contract reference, e.g.:
   - `"CNNSA-(CIM)-IDJKT; Subject: Fixed Q3 OBS,THL,THD,DOC,DOF,SLF\nInclude: ECA"`
   - `"CNSHA-(CCX)-INKTP; Subject Fixed Q3 OBS,THL,THD,DOC,DOF,SLF,CMC\nInclude: ECA,LI"`

**Decoding service strings:**
- Origin code `(service loop code)` destination → e.g., `CNNSA-(CIM)-IDJKT`
- `Subject: Fixed Q3` = locked rate for Q3
- `OBS` = Ocean Base Rate, `THL` = Thailand surcharge, `THD` = THD surcharge, `DOC` = documentation fee, `DOF` = documentation handling, `SLF` = SLF surcharge
- `Include: ECA` = ECA (Emission Control Area) surcharge included in rate

---

### AF — TTAP Comment
**Section:** Comments  
**Content:** Internal recommendation / justification written by traffic coordinator (TTAP = Traffic Team / Account Planner).  
**Examples:**
- `"Recommended for lowest freight cost; shortest transit time; direct shipment however..."` 
- `"Recommend for stability; shortest transit days; long D&D free time days at POD"`
- `"Freight Consolidator will not be able to fixed their freight rates for 6 months"`
- `"Recommended due to good communication and service"`

**Purpose:** Documents rationale for carrier selection. Used during review meetings and for audit trail.

---

### AG — Importer Comment
**Section:** Comments  
**Content:** Feedback, requirements, or confirmations from the importer / consignee / receiving entity.  
**Examples:**
- `"TTTC confirmed and request combine Dem+Dem POD 14 days - TTTC Kittipat"`
- `"TTTC confirmed - TTTC Donnapa"` — TTTC = Thai Traffic Contact name
- `"Cheaper freight cost, Request: Fixed Document Submission - TTI Casandi"`
- `"1. Shipment Schedule stable\n2. Sailing time is sufficient for doc preparation"`
- `"Current carrier, Good Service, Stable Schedule"`

**Note:** TTTC/TTGC/TTIPL prefixes identify the responsible contact person at the importer side.

---

### AH — Exporter Comment
**Section:** Comments  
**Content:** Feedback, notes, or acknowledgments from the exporter / shipper / origin entity.  
**Examples:**
- `"TTGC confirmed - TTGC Huang Xiaomin"`
- `"The system operation is complicated, the process is cumbersome..."`
- `"Frequently space shortages and fails to provide sufficient vessel space"`
- `"Confirmed - TTAF Ryan Marlin"`

**Purpose:** Records exporter's view on carrier performance, operational challenges, or confirmation of terms.

---

## Columns AI–AR (cols 35–44)
Empty. No headers or data. Reserved space or unused range in the workbook.

---

## Data row patterns

### Route group structure
Each trade lane occupies multiple rows:
```
Row N   : B=POL, C=POD, F=programme, G=volume, L=current20ft, M=current40ft
           J=Carrier1 (first carrier, sometimes pre-nominated)
Row N+1 : J=Carrier2, E=WisE ID, N=rate, O=rate, Q-X=schedule, Y-AD=free time
Row N+2 : J=Carrier3, E=WisE ID, ...
...
Row N+k : J=CarrierK (last carrier for this route)
(blank row separating route groups)
```

### Nomination flow
1. Multiple carriers quoted per route (col J)
2. One carrier selected → col K filled with Final Nominated Carrier
3. AF/AG/AH capture stakeholder confirmations
4. AE records the carrier's service agreement code for the fixed-rate contract

### Rate structure
- **L/M** = what is currently charged (baseline)
- **N/O** = new proposal from each carrier (the "tender" rate)
- **P** = conditions attached (EFS, BAF, other surcharges)
- Rates are **all-in USD per container** unless noted with `+ EFS` (surcharge billed separately)

---

## Column coverage in generated Excel (`main.py` output)

| Reference col | Our output col | Auto-filled? | Source |
|---|---|---|---|
| B | A | Yes | config.py ROUTES |
| C | B | Yes | config.py ROUTES |
| D | C | Blank | manual |
| E | D | Blank | manual (WisE ID) |
| F | E | Blank | manual |
| G | F | Blank | manual (volume) |
| H | G | Yes | config.py ROUTES |
| I | H | Yes | config.py ROUTES |
| J | I | Yes | config.py ROUTES (carriers list) |
| K | J | Blank | manual (nomination) |
| L | K | Blank | manual (current rate) |
| M | L | Blank | manual |
| N | M | Blank | manual (new rate) |
| O | N | Blank | manual |
| P | O | Blank | manual (surcharge terms) |
| Q | P | **GoComet API** | transit days |
| R | Q | **GoComet API** | frequency count |
| S | R | **GoComet API** | transshipment (Direct / N transship) |
| T | S | **GoComet API** | vessel name |
| U | T | **GoComet API** | CY closed (ETD−2 est.) |
| V | U | **GoComet API** | ETD day of week |
| W | V | Yes (always 0) | hardcoded |
| X | W | **GoComet API** | ETA day of week |
| Y | X | Blank | no split DEM data |
| Z | Y | Blank | no split DET data |
| AA | Z | Blank* | ShippingRates (India only) |
| AB | AA | Blank | no split DEM data |
| AC | AB | Blank | no split DET data |
| AD | AC | Blank* | ShippingRates (India only) |
| AE | AD | **FreightPulse** | port congestion + disruptions |
| AF | AE | **FreightPulse** | carrier performance metrics |
| AG | AF | Blank | manual |
| AH | AG | Blank | manual |

*ShippingRates.org returns data for India routes only; CN/TH/CA/JP routes return empty.
