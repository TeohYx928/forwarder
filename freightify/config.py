"""
Freight Summary — Configuration
Edit routes, carriers, and API keys here.
"""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ---------------------------------------------------------------------------
# FREIGHTPULSE API
# ---------------------------------------------------------------------------
FP_API_KEY = os.getenv("FP_API_KEY", "")
FP_BASE_URL = "https://freightpulsehq.com"

# ---------------------------------------------------------------------------
# SHIPPINGRATES.ORG API
# No auth required. Free tier: 25 requests/month per IP.
# ---------------------------------------------------------------------------
SR_BASE_URL = "https://shippingrates.org"

# Carrier display name (upper) -> ShippingRates.org line slug
CARRIER_TO_SR_SLUG = {
    "MAERSK":                "maersk",
    "OCEAN NETWORK EXPRESS": "one",
    "COSCO":                 "cosco",
    "YANG MING":             "yangming",
    "MSC":                   "msc",
    "CMA CGM":               "cmacgm",
    "HAPAG-LLOYD":           "hapag-lloyd",
    "HMM":                   "hmm",
    "ZIM":                   "zim",
    # NOT in ShippingRates.org: EVERGREEN, WAN HAI LINES, SITC, OOCL, NYK LINE
    # Freight forwarders (DIMERCO, NNR, KWE): not in any platform
}

# UN/LOCODE -> ISO-2 country code for D&D queries
LOCODE_TO_COUNTRY = {
    "CNDLC": "CN",
    "CNNSA": "CN",
    "CNSHA": "CN",
    "CAVAN": "CA",
    "JPTYO": "JP",
    "THLCH": "TH",
    "IDJKT": "ID",
    "INMAA": "IN",
    "ZADUR": "ZA",
    "PHMNL": "PH",
}

# ---------------------------------------------------------------------------
# FREIGHTPULSE: carrier code mapping for performance lookup
# ---------------------------------------------------------------------------
CARRIER_TO_FP_CODE = {
    "MAERSK":                "MAEU",
    "OCEAN NETWORK EXPRESS": "ONEY",
    "EVERGREEN":             "EGLV",
    "WAN HAI LINES":         "WHLC",
    "COSCO":                 "COSU",
    "YANG MING":             "YMLU",
    "MSC":                   "MSCU",
    "CMA CGM":               "CMDU",
    "HAPAG-LLOYD":           "HLCU",
    "HMM":                   "HDMU",
    "ZIM":                   "ZIMU",
}

# Forwarder -> vessel carrier mapping per route
# Used for D&D inheritance: forwarder rows inherit D&D from vessel carrier
# Source: col T in reference Excel
FORWARDER_VESSEL_MAP = {
    "CNDLC->THLCH": {
        "DIMERCO":              "OOCL",
        "NNR GLOBAL LOGISTICS": "OOCL",
        "KWE":                  "COSCO",
    },
    "CNNSA->THLCH": {
        "DIMERCO":              "RCL",
        "NNR GLOBAL LOGISTICS": "EVERGREEN",
        "KWE":                  "COSCO",
    },
    "CNSHA->THLCH": {
        "DIMERCO":              "SITC CONTAINER LINES",
        "NNR GLOBAL LOGISTICS": "SITC CONTAINER LINES",
        "KWE":                  "COSCO",
    },
    "CAVAN->THLCH": {},
    "JPTYO->THLCH": {},
}

# Disruption regions relevant to Asia-Pacific routes
RELEVANT_DISRUPTION_REGIONS = {
    "Asia",
    "Southeast Asia",
    "South Asia",
    "Asia-Pacific",
}

# ---------------------------------------------------------------------------
# ROUTES
# pol_code / pod_code: UN/LOCODE
# pol_name / pod_name: display names in Excel
# carriers: ordered list — one row per carrier in output
# ---------------------------------------------------------------------------
ROUTES = [
    {
        "pol_code": "CNDLC",
        "pod_code": "THLCH",
        "pol_name": "Dalian (CN)",
        "pod_name": "Laemchabang (TH)",
        "carriers": [
            "DIMERCO", "NNR GLOBAL LOGISTICS", "KWE",
            "SITC CONTAINER LINES", "MAERSK", "OOCL",
        ],
    },
    {
        "pol_code": "CNNSA",
        "pod_code": "THLCH",
        "pol_name": "Nansha (CN)",
        "pod_name": "Laemchabang (TH)",
        "carriers": [
            "DIMERCO", "NNR GLOBAL LOGISTICS", "KWE",
            "SITC CONTAINER LINES", "MAERSK", "OOCL",
        ],
    },
    {
        "pol_code": "CNSHA",
        "pod_code": "THLCH",
        "pol_name": "Shanghai (CN)",
        "pod_name": "Laemchabang (TH)",
        "carriers": [
            "DIMERCO", "NNR GLOBAL LOGISTICS", "KWE",
            "SITC CONTAINER LINES", "MAERSK", "OOCL",
        ],
    },
    {
        "pol_code": "CAVAN",
        "pod_code": "THLCH",
        "pol_name": "Vancouver (CA)",
        "pod_name": "Laemchabang (TH)",
        "carriers": [
            "OCEAN NETWORK EXPRESS", "EVERGREEN", "WAN HAI LINES",
            "COSCO", "MAERSK", "YANG MING",
        ],
    },
    {
        "pol_code": "JPTYO",
        "pod_code": "THLCH",
        "pol_name": "Tokyo (JP)",
        "pod_name": "Laemchabang (TH)",
        "carriers": [
            "OCEAN NETWORK EXPRESS", "EVERGREEN", "WAN HAI LINES",
            "COSCO", "MAERSK", "NYK LINE",
        ],
    },
]

# ---------------------------------------------------------------------------
# EXCEL COLUMN DEFINITIONS (A to AG, 33 columns)
# Order must match row_data list in excel_gen.py
# ---------------------------------------------------------------------------
COLUMNS = [
    "Port Of Loading",              # A  (col 1)
    "Port Of Discharge",            # B  (col 2)
    "Shipping Calendar Control",    # C  (col 3)
    "WisE Shipping Route ID",       # D  (col 4)
    "WisE Shipping Route Desc",     # E  (col 5)
    "Forecast for 6 months",        # F  (col 6)
    "Port Of Loading (Ref)",        # G  (col 7)
    "Port Of Discharge (Ref)",      # H  (col 8)
    "Carriers",                     # I  (col 9)
    "Final Nominated Carrier",      # J  (col 10)
    "Current Selling (20ft)",       # K  (col 11)
    "Current Selling (40ft)",       # L  (col 12)
    "New Selling (20ft)",           # M  (col 13)
    "New Selling (40ft)",           # N  (col 14)
    "Freight condition (Sales)",    # O  (col 15)
    "Transit day",                  # P  (col 16)
    "Frequency weekly",             # Q  (col 17)
    "Transhipment Port",            # R  (col 18)
    "Other's Vessel/Provider",      # S  (col 19)
    "CY Closed",                    # T  (col 20)
    "Day of ETD from POL",          # U  (col 21)
    "Start Depart from POL",        # V  (col 22)  always 0
    "Duration POD to inland",       # W  (col 23)
    "Demurrage (POL)",              # X  (col 24)
    "Detention (POL)",              # Y  (col 25)
    "Combined DEM+DET (POL)",       # Z  (col 26)
    "Demurrage (POD)",              # AA (col 27)
    "Detention (POD)",              # AB (col 28)
    "Combined DEM+DET (POD)",       # AC (col 29)
    "Remarks",                      # AD (col 30)
    "TTAP Comment",                 # AE (col 31)
    "Importer Comment",             # AF (col 32)
    "Exporter Comment",             # AG (col 33)
]
