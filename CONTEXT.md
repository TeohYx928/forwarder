# FreightPulse Freight Summary Generator

System that fetches market intelligence from the FreightPulse API and generates a Freight Summary Excel for carrier nomination decisions on sea freight routes.

## Language

**Route**:
A POL→POD port pair with a fixed list of candidate Carriers. Each Route produces multiple rows in the Freight Summary — one per Carrier.
_Avoid_: Lane, leg, corridor

**POL (Port of Loading)**:
The origin port where cargo is loaded. Identified by UN/LOCODE (e.g. CNDLC = Dalian, CN).
_Avoid_: Origin, source port, departure port

**POD (Port of Discharge)**:
The destination port where cargo is unloaded. Identified by UN/LOCODE (e.g. THLCH = Laemchabang, TH).
_Avoid_: Destination, delivery port, arrival port

**Carrier**:
A freight forwarder or shipping line that operates on a Route. Listed in column I of the Freight Summary. Not all Carriers have FreightPulse performance data — forwarders (DIMERCO, NNR, KWE) are config-only; shipping lines (Maersk, ONE, Evergreen) have FreightPulse records.
_Avoid_: Shipper, provider, vendor

**Final Nominated Carrier**:
The single Carrier selected for a Route after human review of all Carrier rows. Stored in column J. Always manual — the system never pre-fills this.
_Avoid_: Selected carrier, preferred carrier, winning carrier

**Current Selling Rate**:
The freight rate (20ft and 40ft) from the previous period. Stored in columns K and L. Always manual — carried over from the prior Freight Summary.
_Avoid_: Old rate, existing rate, historical rate

**New Selling Rate**:
The freight rate (20ft and 40ft) being evaluated for the new period. Stored in columns M and N. Always manual — FreightPulse does not provide route-specific carrier quotes for these routes.
_Avoid_: New rate, target rate, proposed rate

**Freight Summary**:
The Excel output file (sheet: FCL V-V CIF) with 33 columns (A–AG). One row per Carrier per Route. Used by TTAP, Importer, and Exporter to review and nominate carriers.
_Avoid_: Report, spreadsheet, output file

**Remarks**:
Column AD. Auto-populated by the system from FreightPulse port congestion data (POL and POD) and active disruption alerts relevant to Asia-Pacific routes.
_Avoid_: Notes, comments, description

**TTAP Comment**:
Column AE. Auto-populated with FreightPulse carrier performance metrics (on-time %, reliability score, avg delay) where the Carrier is a known shipping line. Empty for forwarders.
_Avoid_: Internal comment, logistics comment

**Market Index Row**:
Row 1 of the Freight Summary. A single merged cell showing the FreightPulse global market indices (FBX, SCFI, WCI) at generation time. Informational only — not a data row.
_Avoid_: Title row, summary row

## Flagged ambiguities

**"Carriers" vs shipping lines vs forwarders**: In the Freight Summary, column I mixes freight forwarders (DIMERCO, NNR, KWE) and shipping lines (MAERSK, OOCL, ONE). FreightPulse only has data on shipping lines. The system treats both as "Carriers" for column I purposes; FreightPulse performance data enriches column AE only for shipping lines.

## Example dialogue

> **Dev**: Should I pull the Carrier list from the FreightPulse API?
> **Domain expert**: No — FreightPulse doesn't know which Carriers operate on our specific Routes. The Carrier list is hardcoded per Route in config.

> **Dev**: Where do the New Selling Rates come from?
> **Domain expert**: Those come from the Carriers themselves after negotiation. FreightPulse only gives market indices, not per-Carrier quotes. Leave columns M and N blank — the logistics team fills them in.

> **Dev**: What goes in Remarks?
> **Domain expert**: Port congestion at the POL and POD, plus any active disruptions. That's what FreightPulse can actually give us for these Routes.
