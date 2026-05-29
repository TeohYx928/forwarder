"""
Xeneta API client — rate benchmarks and schedule reliability.

Integration status: RESEARCH ONLY — no API access obtained.

Base URL: https://api.xeneta.com/v3.0
Auth: X-Auth header. Max 31-day date range per request.

Target columns and endpoint mapping:
  K/L  (Current Selling 20ft/40ft) <- GET /ocean/market-rates
       Returns low/median/high benchmarks (USD/container) for a trade lane.
       Covers all current routes. Use as market benchmark, not contracted rate.

  M/N  (New Selling 20ft/40ft)     <- GET /ocean/carrier-spread
       Returns carrier-specific mean rate.
       Confirmed carriers: MAERSK (maersk_line), ONE (ocean_network_express).
       NOT available: EVERGREEN, WAN HAI, COSCO, YANG MING, DIMERCO, NNR, KWE, OOCL, SITC, NYK.

  AE   (TTAP Comment)              <- GET /ocean/schedule-reliability
       Returns reliability_percent + avg_late_arrivals_in_days.
       Confirmed: MAERSK, ONE, YANG MING (yang_ming_lines).
       Not confirmed: EVERGREEN, WAN HAI, COSCO.

API docs: https://help.xeneta.com/reference/api

TODO:
  1. Obtain API account
  2. Implement /ocean/market-rates for cols K/L
  3. Implement /ocean/carrier-spread for cols M/N (partial carrier coverage)
  4. Supplement or replace FreightPulse col AE with /ocean/schedule-reliability
"""


def get_market_rates(pol_code: str, pod_code: str, date_from: str, date_to: str, **kwargs):
    raise NotImplementedError(
        "Xeneta not yet integrated. No API access. "
        "See fowarder/xeneta/client.py for details."
    )


def get_carrier_spread(pol_code: str, pod_code: str, carrier: str, **kwargs):
    raise NotImplementedError(
        "Xeneta not yet integrated. No API access."
    )


def get_schedule_reliability(carrier: str, **kwargs):
    raise NotImplementedError(
        "Xeneta not yet integrated. No API access."
    )
