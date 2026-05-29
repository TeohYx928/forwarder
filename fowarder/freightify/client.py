"""
Freightify platform client.

Integration status: PENDING — demo meeting booked, awaiting confirmation.

NOTE: "Freightify" here refers to the external vendor (https://www.freightify.com),
not this repository. The folder name matches the vendor name intentionally.

Target columns: unknown — all coverage depends on meeting outcome.

Questions to assess at the meeting:
  - Does it return rates for CN/CA/JP -> TH lanes?
  - Which carriers are on the platform — DIMERCO, NNR, KWE, MAERSK, ONE, EVERGREEN?
  - Contracted rate storage or spot rates only?
  - D&D free time days available via API?
  - Vessel schedule details (transit days, transshipment, ETD/ETA) available?
  - API pricing and quota?

TODO:
  1. Attend demo meeting
  2. Assess column and carrier coverage
  3. Obtain API access
  4. Implement client and wire into excel_gen.py
"""


def get_rates(pol_code: str, pod_code: str, carrier: str, **kwargs):
    raise NotImplementedError(
        "Freightify platform not yet integrated. Meeting pending. "
        "See fowarder/freightify/client.py for details."
    )
