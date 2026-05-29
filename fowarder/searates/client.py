"""
Searates API client — spot freight rates.

Integration status: PENDING — API key not yet obtained.

Target columns: M/N (New Selling 20ft/40ft) as spot market benchmark.
                P-W (schedule) — coverage for current routes unknown until tested.

Web test (Dalian -> Laem Chabang, FCL 40HC, Jun 2026):
  Returned: TBN, SITC
  Missing: MAERSK, ONE, DIMERCO, NNR, KWE (all nominated carriers)
  Note: contracted forwarders do not participate in public spot marketplaces.

API docs: https://www.searates.com/integrations/api-container-tracking/

TODO:
  1. Obtain API key (apply at URL above)
  2. Test rate endpoint for CN/CA/JP -> TH lanes with config carriers
  3. Assess schedule endpoint coverage
  4. Implement client and wire into excel_gen.py
"""


def get_rates(pol_code: str, pod_code: str, carrier: str, **kwargs):
    raise NotImplementedError(
        "Searates not yet integrated. API approval pending. "
        "See fowarder/searates/client.py for details."
    )


def get_schedule(pol_code: str, pod_code: str, **kwargs):
    raise NotImplementedError(
        "Searates not yet integrated. API approval pending."
    )
