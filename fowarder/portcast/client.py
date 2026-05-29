"""
Portcast API client — AI-powered vessel schedule predictions and port intelligence.

Integration status: PENDING — demo / access request not yet completed.

Potential target columns:
  P-W  (schedule) — predictive ETD/ETA, transit time, vessel tracking
  AD   (Remarks)  — port congestion and delay predictions

API docs: https://www.portcast.io/
Contact: request demo via website

TODO:
  1. Complete demo / access request at portcast.io
  2. Assess endpoint coverage for CN/CA/JP -> TH lanes
  3. Evaluate overlap with GoComet (cols P-W) and FreightPulse (col AD)
  4. Implement client and wire into excel_gen.py and json_gen.py
"""


def get_schedule(pol_code: str, pod_code: str, **kwargs):
    raise NotImplementedError(
        "Portcast not yet integrated. Demo pending. "
        "See fowarder/portcast/client.py for details."
    )


def get_port_intelligence(port_code: str, **kwargs):
    raise NotImplementedError(
        "Portcast not yet integrated. Demo pending."
    )
