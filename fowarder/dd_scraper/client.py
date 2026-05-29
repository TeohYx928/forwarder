"""
D&D (Demurrage and Detention) free-time data client.

Integration status: PENDING — no live data source available yet.

Target columns: X (Demurrage POL), Y (Detention POL), Z (Combined POL),
                AA (Demurrage POD), AB (Detention POD), AC (Combined POD)

Previous approach (removed 2026-05-29):
  Data was loaded from manually-maintained JSON files (dd_contracted.json,
  dd_standard.json) sourced from the reference Excel. Removed because it
  introduced a hidden dependency on manual updates outside this tool.
  See docs/adr/0002-remove-manual-dd-data.md.

Web scraper (removed 2026-05-29):
  All carrier sites block text extraction — PNG images, JS SPAs, DNS failures.
  See docs/adr/0001-remove-shippingrates-and-dd-webscraper.md.

Pending candidates for live D&D data:
  Freightify   fowarder/freightify/client.py   Demo meeting pending
  Searates     fowarder/searates/client.py      Meeting 4 Jun 2026 2pm MYT
  Xeneta       fowarder/xeneta/client.py        API approval pending (research shows no D&D coverage)
  Portcast     fowarder/portcast/client.py      Internal confirmation pending (port intel, not D&D)

TODO:
  1. Assess D&D coverage at Freightify demo and Searates meeting
  2. Implement client once a live source is confirmed
  3. Wire into fowarder/excel_gen.py and fowarder/json_gen.py
"""


def get_dd_free_days(pol_code: str, pod_code: str, carrier: str, **kwargs):
    raise NotImplementedError(
        "D&D live data source not yet integrated. Cols X-AC blank pending API access. "
        "See fowarder/dd_scraper/client.py for details."
    )
