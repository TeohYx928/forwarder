"""
Freightos API client — spot freight rates.

Integration status: PENDING — API key not yet obtained.

Target columns: M/N (New Selling 20ft/40ft) as spot market benchmark.

Web test (Dalian -> Laem Chabang, FCL 40HC, Jun 2026):
  Returned: Seabay only — none of our nominated carriers present.
  Weakest coverage of the two evaluated spot platforms for current trade lanes.

API docs: https://developers.freightos.com/apis

TODO:
  1. Obtain API key (apply at URL above)
  2. Test whether programmatic queries return better carrier coverage than web UI
  3. Assess overlap with Searates before integrating both
  4. Implement client and wire into excel_gen.py
"""


def get_rates(pol_code: str, pod_code: str, carrier: str, **kwargs):
    raise NotImplementedError(
        "Freightos not yet integrated. API approval pending. "
        "See fowarder/freightos/client.py for details."
    )
