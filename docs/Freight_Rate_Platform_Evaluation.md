# Freight Rate Platform Evaluation — Searates & Freightos

*Preliminary Findings*

---

## Overview

Two freight rate platforms were evaluated for their potential to automate carrier price comparison against our existing negotiated rates: **Searates** and **Freightos**. Both platforms offer web-based access for exploratory testing and API integration for production use.

---

## Current Access Status

| Platform | Web Access | API Status |
|---|---|---|
| Searates | Available (free) | Pending approval post-demo |
| Freightos | Available (free) | Pending approval |

Web access was used to validate the quality and coverage of rate data returned for our active trade lanes.

---

## Test Query & Findings

A sample query was run on both platforms using the following parameters matching our active Dalian → Laem Chabang lane:

- **POL:** Dalian, CN
- **POD:** Laem Chabang, TH
- **Container:** FCL 40' HC
- **Date:** June 2026

| Platform | Carriers Returned | Gap vs. Our Spreadsheet |
|---|---|---|
| Searates | TBN, SITC | Missing: DIMЕРCO, NNR, KWE, Maersk |
| Freightos | Seabay only | Missing: all nominated carriers |

**Key observation:** None of our currently nominated carriers (DIMЕРCO, NNR Global Logistics, KWE) appeared in either platform's results for this lane. This suggests that these platforms primarily surface **spot market rates** from carriers with open digital distribution, whereas our contracted rates are negotiated directly and managed outside public marketplaces.

---

## Limitations Identified

- **Carrier coverage is incomplete** — platforms reflect carriers who have opted into digital rate distribution, which excludes many of our contracted forwarders
- **Rates returned are spot rates**, not contracted rates — direct comparison to our negotiated pricing in the freight summary may not be apples-to-apples
- **API access not yet available** — full evaluation of data structure, refresh frequency, and integration feasibility is pending approval on both platforms

---

## Recommended Next Steps

1. Obtain API access for both Searates and Freightos and assess the rate data schema against our WisE Shipping Route structure
2. Use platform data as a **spot rate benchmark** rather than a replacement for contracted carrier rates
3. Expand test queries to cover the **Nansha → Jakarta** lane to check carrier coverage for that route as well
4. Confirm with DIMЕРCO and other nominated carriers whether they support any direct **API or EDI rate feed** that could be integrated separately

---

## Reference Links

- [Searates Web Access Logistics Explorer](https://www.searates.com/logistics-explorer/)
- [Freightos Web Access Logistics Explorer](https://ship.freightos.com/)
- [Searates API — Container Tracking](https://www.searates.com/integrations/api-container-tracking/)
- [Freightos API Documentation](https://developers.freightos.com/apis)
