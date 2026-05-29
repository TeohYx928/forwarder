# Freightify API → Excel 数据获取与组织 具体方案

## 目标

通过调用 Freightify API，自动获取运费数据，并组织成与现有 `Freight Summary - Submission to Exp & Imp.xlsx` 完全一致的格式。

---

## 1. Excel 目标格式（精确列定义）

你的 Excel 有以下精确列结构（共 31 个有效字段）：

```
A: Port Of Loading          → Dalian (CN), Nansha (CN), Shanghai (CN)...
B: Port Of Discharge        → Laemchabang (TH), Jakarta (ID)...
C: Shipping Calendar Control → (内部管理字段)
D: WisE Shipping Route ID   → SRCNTH001, SRCNID004...
E: WisE Shipping Route Desc → C1 > TH MONTHLY SEA DAL-BKK
F: Forecast for 6 months    → 6x20ft / 21x40ft
G: Port Of Loading (重复)   → 同A
H: Port Of Discharge (重复) → 同B
I: Carriers                 → DIMERCO, NNR, KWE, MAERSK...
J: Final Nominated Carrier  → DIMERCO
K: Current Selling (20ft)   → 715
L: Current Selling (40ft)   → 855
M: New Selling (20ft)       → 900
N: New Selling (40ft)       → 1155
O: Freight condition (Sales)→ Subject to EFS
P: Transit day              → 11, 14, 18
Q: Frequency weekly         → 1, 2
R: Transhipment Port        → Qingdao, Singapore...
S: Other's Vessel/Provider  → OOCL, COSCO, ONE...
T: CY Closed                → Thu, Fri, Sat
U: Day of ETD from POL      → Mon, Wed, Fri
V: Start Depart from POL    → 0
W: Duration POD to inland   → Mon, Fri
X: Demurrage (POL)          → 3, 5, 7
Y: Detention (POL)          → 3, 7, 10
Z: Combined DEM+DET (POL)   → 7, 9, 14
AA: Demurrage (POD)         → 3, 7
AB: Detention (POD)         → 7, 14, 21
AC: Combined DEM+DET (POD)  → 7, 14, 21
AD: Remarks                 → 航线代码、附加费说明
AE: TTAP Comment            → 推荐理由
AF: Importer Comment        → 进口方确认
AG: Exporter Comment        → 出口方反馈
```

---

## 2. API 调用流程（Step by Step）

### 整体流程图

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│  Step 1: 准备航线清单                                                │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ 从 WisE 系统导出所有活跃航线                                  │   │
│  │ → POL/POD 对 + UN/LOCODE 映射                                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼                                      │
│  Step 2: 获取 OAuth2 Token                                          │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ POST /oauth2/token → Bearer Token (有效期 1200s)             │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼                                      │
│  Step 3: 逐航线调用费率 API                                         │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ GET /v1/prices?mode=FCL&originPort=X&destinationPort=Y       │   │
│  │ → 每条航线返回多个 carrier 的报价                             │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼                                      │
│  Step 4: 调用船期 API 补充时刻信息                                   │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ GET /v1/schedules?origin=X&destination=Y&departureDate=Z     │   │
│  │ → 获取 ETD/ETA/截关日/船舶信息                                │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼                                      │
│  Step 5: 数据转换 & 映射                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ API 响应 JSON → Excel 列格式                                  │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼                                      │
│  Step 6: 合并内部数据 & 导出 Excel                                   │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │ 补充 WisE Route ID、Forecast、Comments 等内部字段             │   │
│  │ → 输出最终 Excel                                              │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 3. 具体 API 调用与字段映射

### Step 1: 准备航线清单（本地配置）

```python
# 航线配置表 - 从现有 Excel 提取
ROUTES = [
    {"pol": "CNDLC", "pod": "THLCH", "wise_id": "SRCNTH001", "desc": "C1 > TH MONTHLY SEA DAL-BKK", "forecast": "6x20ft / 21x40ft"},
    {"pol": "CNNSA", "pod": "IDJKT", "wise_id": "SRCNID004", "desc": "C2 > ID MONTHLY SEA", "forecast": "6x20ft / 20x40ft"},
    {"pol": "CNNSA", "pod": "THLCH", "wise_id": "SRCNTH002", "desc": "C2 > TH MONTHLY SEA1", "forecast": "15x20ft / 50x40ft"},
    {"pol": "CNNSA", "pod": "INMAA", "wise_id": "SRCNIN001", "desc": "GZ>IN Monthly Sea", "forecast": "10x20ft / 330x40ft"},
    {"pol": "CNNSA", "pod": "ZADUR", "wise_id": "SRCNZA002", "desc": "CNHUANGPU>DURBAN SEA", "forecast": "6x20ft / 2x40ft"},
    {"pol": "CNSHA", "pod": "IDJKT", "wise_id": "SRCNID003", "desc": "C3 > ID MONTHLY SEA", "forecast": "6x20ft / 21x40ft"},
    {"pol": "CNSHA", "pod": "INKTP", "wise_id": "SRCNIN005", "desc": "SH>IN Monthly Sea", "forecast": "20x20ft / 20x40ft"},
    {"pol": "CNSHA", "pod": "PHMNL", "wise_id": "Orion Lite", "desc": "Orion Lite", "forecast": "7x20ft / 8x40ft"},
    # ... 更多航线
]

# UN/LOCODE 映射表
PORT_MAPPING = {
    "Dalian (CN)": "CNDLC",
    "Nansha (CN)": "CNNSA",
    "Shanghai (CN)": "CNSHA",
    "Laemchabang (TH)": "THLCH",
    "Jakarta (ID)": "IDJKT",
    "Chennai (IN)": "INMAA",
    "Kattupalli (IN)": "INKTP",
    "Durban (ZA)": "ZADUR",
    "Manila, North Port (PH)": "PHMNL",
    # ... 更多港口
}
```

### Step 2: 获取 Token

```python
import requests
import base64

def get_token(client_id, client_secret, username, password):
    """获取 OAuth2 Bearer Token"""
    url = f"{BASE_URL}/oauth2/token"
    credentials = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    
    headers = {
        "Authorization": f"Basic {credentials}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {
        "grant_type": "password",
        "scope": "*",
        "username": username,
        "password": password
    }
    
    resp = requests.post(url, headers=headers, data=data)
    token_data = resp.json()
    return token_data["access_token"]  # 有效期 1200秒
```

### Step 3: 调用费率 API

```python
def search_rates(token, origin_port, dest_port, departure_date):
    """
    搜索 FCL 费率
    一次调用返回该航线所有承运商的报价
    """
    url = f"{BASE_URL}/v1/prices"
    headers = {"Authorization": f"Bearer {token}"}
    
    params = {
        "mode": "FCL",
        "originPort": origin_port,        # 例: "CNDLC"
        "destinationPort": dest_port,      # 例: "THLCH"
        "departureDate": departure_date,   # 例: "2026-07-15"
        "containers": "1X20GPX25000XKGs,1X40GPX25000XKGs",  # 同时查 20ft 和 40ft
        "requestedLegs": "ORIGIN,FREIGHT,DESTINATION",
        "requestedOfferType": "COMBINED"
    }
    
    resp = requests.get(url, headers=headers, params=params)
    return resp.json()
```

**API 响应示例：**
```json
{
  "reqId": "abc123",
  "offers": [
    {
      "freightifyId": "offer_001",
      "match": "EXACT",
      "productOffer": {
        "carrierScac": "OOCL",
        "carrierName": "OOCL",
        "offerType": {"source": "SPOT"},
        "originPort": "CNDLC",
        "destinationPort": "THLCH",
        "viaPol": "",
        "viaPod": ""
      },
      "productPrice": {
        "transitTimeInDays": "11",
        "totalUSDAmount": 715,
        "validFrom": "01-Jul-2026",
        "validTo": "31-Jul-2026",
        "charges": [
          {"description": "Basic Ocean Freight", "amount": 680, "containerBasis": "20GP", "rateTypeCode": "FREIGHT"},
          {"description": "Emergency Fuel Surcharge", "amount": 35, "containerBasis": "20GP", "rateTypeCode": "FREIGHT"}
        ],
        "dndConditions": [
          {"chargeType": "Demurrage", "direction": "Export", "containerSizeType": "20DRY", "freetimeGrantInDays": 7},
          {"chargeType": "Detention", "direction": "Export", "containerSizeType": "20DRY", "freetimeGrantInDays": 7},
          {"chargeType": "Demurrage", "direction": "Import", "containerSizeType": "20DRY", "freetimeGrantInDays": 7},
          {"chargeType": "Detention", "direction": "Import", "containerSizeType": "20DRY", "freetimeGrantInDays": 14}
        ],
        "remarks": "Subject to EFS",
        "serviceType": "CY/CY"
      }
    },
    {
      "productOffer": {
        "carrierScac": "MAEU",
        "carrierName": "MAERSK",
        ...
      },
      ...
    }
  ]
}
```

### Step 4: 调用船期 API

```python
def search_schedules(token, origin, destination, departure_date):
    """
    获取船期信息 - 补充 ETD/ETA/截关日/船舶等
    """
    url = f"{BASE_URL}/v1/schedules"
    headers = {"Authorization": f"Bearer {token}"}
    
    params = {
        "origin": origin,           # "CNDLC"
        "destination": destination,  # "THLCH"
        "departureDate": departure_date,
        "duration": "4"             # 搜索未来4周
    }
    
    resp = requests.get(url, headers=headers, params=params)
    return resp.json()
```

**船期响应示例：**
```json
{
  "schedules": [
    {
      "sailingDate": "2026-07-14",
      "transitTime": "11",
      "carrierCode": "OOCL",
      "fromLocation": {
        "unLocCode": "CNDLC",
        "portName": "Dalian",
        "departure": "2026-07-14T00:00:00"
      },
      "toLocation": {
        "unLocCode": "THLCH",
        "portName": "Laem Chabang",
        "arrival": "2026-07-25T00:00:00"
      },
      "viaPol": "",
      "viaPod": "",
      "scheduleDetails": [
        {
          "transport": {
            "vessel": {"name": "OOCL TOKYO", "imoNumber": "9445483"},
            "transportMode": "VESSEL",
            "voyageNumber": "026E"
          },
          "deadLines": [
            {"name": "CY Cutoff", "code": "CY_CUTOFF", "date": "2026-07-11T16:00:00"},
            {"name": "SI Cutoff", "code": "SI_CUTOFF", "date": "2026-07-10T12:00:00"}
          ],
          "serviceCode": "FE3",
          "serviceName": "Far East Loop 3"
        }
      ]
    }
  ]
}
```

---

## 4. 字段映射规则（API → Excel）

### 核心映射表

| Excel 列 | 数据来源 | API 字段路径 | 转换逻辑 |
|-----------|----------|-------------|----------|
| **A: Port Of Loading** | 本地配置 | — | PORT_MAPPING 反查 |
| **B: Port Of Discharge** | 本地配置 | — | PORT_MAPPING 反查 |
| **C: Shipping Calendar Control** | WisE 系统 | — | 内部字段，API 无法提供 |
| **D: WisE Shipping Route ID** | 本地配置 | — | 内部字段 |
| **E: WisE Shipping Route Desc** | 本地配置 | — | 内部字段 |
| **F: Forecast for 6 months** | WisE 系统 | — | 内部字段，API 无法提供 |
| **I: Carriers** | API 费率 | `offers[].productOffer.carrierName` | 直接取值 |
| **J: Final Nominated Carrier** | 人工决策 | — | 需人工选定 |
| **K: Current Selling (20ft)** | 历史数据 | — | 上期数据保留 |
| **L: Current Selling (40ft)** | 历史数据 | — | 上期数据保留 |
| **M: New Selling (20ft)** | API 费率 | `offers[].productPrice.charges[]` | 筛选 containerBasis=20GP，求和 |
| **N: New Selling (40ft)** | API 费率 | `offers[].productPrice.charges[]` | 筛选 containerBasis=40GP，求和 |
| **O: Freight condition** | API 费率 | `offers[].productPrice.remarks` | 直接取值 |
| **P: Transit day** | API 费率 | `offers[].productPrice.transitTimeInDays` | 直接取值 |
| **Q: Frequency weekly** | API 船期 | 统计同一承运商每周航次数 | 计算值 |
| **R: Transhipment Port** | API 费率 | `offers[].productOffer.viaPod` | 空=直航，有值=中转港 |
| **S: Other's Vessel/Provider** | API 船期 | `scheduleDetails[].transport.vessel.name` | 取承运商名 |
| **T: CY Closed** | API 船期 | `scheduleDetails[].deadLines[code=CY_CUTOFF].date` | 转为星期几 |
| **U: Day of ETD from POL** | API 船期 | `fromLocation.departure` | 转为星期几 |
| **V: Start Depart from POL** | 固定值 | — | 通常为 0 |
| **W: Duration POD to inland** | API 船期 | `toLocation.arrival` | 转为星期几(ETA) |
| **X: Demurrage (POL)** | API 费率 | `dndConditions[chargeType=Demurrage, direction=Export]` | `.freetimeGrantInDays` |
| **Y: Detention (POL)** | API 费率 | `dndConditions[chargeType=Detention, direction=Export]` | `.freetimeGrantInDays` |
| **Z: Combined DEM+DET (POL)** | API 费率 | `dndConditions[chargeType=Storage, direction=Export]` | 或 X+Y 计算 |
| **AA: Demurrage (POD)** | API 费率 | `dndConditions[chargeType=Demurrage, direction=Import]` | `.freetimeGrantInDays` |
| **AB: Detention (POD)** | API 费率 | `dndConditions[chargeType=Detention, direction=Import]` | `.freetimeGrantInDays` |
| **AC: Combined DEM+DET (POD)** | API 费率 | `dndConditions[chargeType=Storage, direction=Import]` | 或 AA+AB 计算 |
| **AD: Remarks** | API 费率 | `productPrice.remarks` + `ratesBy[].remarks` | 合并 |
| **AE: TTAP Comment** | 人工输入 | — | API 无法提供 |
| **AF: Importer Comment** | 人工输入 | — | API 无法提供 |
| **AG: Exporter Comment** | 人工输入 | — | API 无法提供 |

---

## 5. 完整 Python 实现代码

```python
"""
Freightify API → Freight Summary Excel 自动生成
"""
import requests
import base64
import pandas as pd
from datetime import datetime, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side

# ============================================================
# 配置
# ============================================================
BASE_URL = "https://api.freightify.com"  # 实际 URL 需确认
CLIENT_ID = "your_client_id"
CLIENT_SECRET = "your_client_secret"
USERNAME = "your_username"
PASSWORD = "your_password"

# 航线配置
ROUTES = [
    {"pol_code": "CNDLC", "pod_code": "THLCH", "pol_name": "Dalian (CN)\nHC", "pod_name": "Laemchabang (TH)", 
     "wise_id": "SRCNTH001", "wise_desc": "C1 > TH MONTHLY SEA DAL-BKK\nC1 > TH MONTHLY SEA DAL-LCH", "forecast": "6x20ft / 21x40ft"},
    {"pol_code": "CNNSA", "pod_code": "IDJKT", "pol_name": "Nansha (CN)", "pod_name": "Jakarta (ID)",
     "wise_id": "SRCNID004", "wise_desc": "C2 > ID MONTHLY SEA", "forecast": "6x20ft / 20x40ft"},
    {"pol_code": "CNNSA", "pod_code": "THLCH", "pol_name": "Nansha (CN)", "pod_name": "Laemchabang (TH)",
     "wise_id": "SRCNTH002", "wise_desc": "C2 > TH MONTHLY SEA1\nC2 > TH MONTHLY SEA2", "forecast": "15x20ft / 50x40ft"},
    {"pol_code": "CNNSA", "pod_code": "INMAA", "pol_name": "Nansha (CN)", "pod_name": "Chennai (IN)",
     "wise_id": "SRCNIN001", "wise_desc": "GZ>IN Monthly Sea (For I1)", "forecast": "10x20ft / 330x40ft"},
    {"pol_code": "CNNSA", "pod_code": "ZADUR", "pol_name": "Nansha (CN)", "pod_name": "Durban (ZA)",
     "wise_id": "SRCNZA002", "wise_desc": "CNHUANGPU>DURBAN SEA", "forecast": "6x20ft / 2x40ft"},
    {"pol_code": "CNSHA", "pod_code": "IDJKT", "pol_name": "Shanghai (CN)\nGP / HC", "pod_name": "Jakarta (ID)",
     "wise_id": "SRCNID003", "wise_desc": "C3 > ID MONTHLY SEA", "forecast": "6x20ft / 21x40ft"},
    {"pol_code": "CNSHA", "pod_code": "INKTP", "pol_name": "Shanghai (CN)", "pod_name": "Kattupalli (IN)",
     "wise_id": "SRCNIN005", "wise_desc": "SH>IN Monthly Sea (For I1)", "forecast": "20x20ft / 20x40ft"},
    {"pol_code": "CNSHA", "pod_code": "PHMNL", "pol_name": "Shanghai (CN)", "pod_name": "Manila, North Port (PH)",
     "wise_id": "Orion Lite", "wise_desc": "Orion Lite", "forecast": "7x20ft / 8x40ft"},
]

# ============================================================
# API 调用函数
# ============================================================

class FreightifyClient:
    def __init__(self):
        self.token = None
        self.token_expiry = None
    
    def authenticate(self):
        """获取/刷新 Token"""
        url = f"{BASE_URL}/oauth2/token"
        credentials = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
        headers = {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/x-www-form-urlencoded"
        }
        data = f"grant_type=password&scope=*&username={USERNAME}&password={PASSWORD}"
        
        resp = requests.post(url, headers=headers, data=data)
        resp.raise_for_status()
        token_data = resp.json()
        
        self.token = token_data["access_token"]
        self.token_expiry = datetime.now() + timedelta(seconds=token_data["expires_in"] - 60)
    
    def _ensure_token(self):
        if not self.token or datetime.now() >= self.token_expiry:
            self.authenticate()
    
    def search_fcl_rates(self, origin_port, dest_port, departure_date):
        """搜索 FCL 费率 - 返回所有承运商报价"""
        self._ensure_token()
        url = f"{BASE_URL}/v1/prices"
        headers = {"Authorization": f"Bearer {self.token}"}
        params = {
            "mode": "FCL",
            "originPort": origin_port,
            "destinationPort": dest_port,
            "departureDate": departure_date,
            "containers": "1X20GPX25000XKGs,1X40GPX25000XKGs",
            "requestedLegs": "ORIGIN,FREIGHT,DESTINATION",
            "requestedOfferType": "COMBINED"
        }
        resp = requests.get(url, headers=headers, params=params)
        resp.raise_for_status()
        return resp.json()
    
    def search_schedules(self, origin, destination, departure_date):
        """搜索船期"""
        self._ensure_token()
        url = f"{BASE_URL}/v1/schedules"
        headers = {"Authorization": f"Bearer {self.token}"}
        params = {
            "origin": origin,
            "destination": destination,
            "departureDate": departure_date,
            "duration": "4"
        }
        resp = requests.get(url, headers=headers, params=params)
        resp.raise_for_status()
        return resp.json()


# ============================================================
# 数据转换函数
# ============================================================

def extract_rate_by_container(charges, container_basis):
    """从 charges 数组中提取指定柜型的总费率"""
    total = 0
    for charge in charges:
        if charge.get("containerBasis") == container_basis:
            total += charge.get("amount", 0)
    return total if total > 0 else None

def extract_dnd(dnd_conditions, charge_type, direction, container_size="20DRY"):
    """提取 DnD 免费天数"""
    for cond in (dnd_conditions or []):
        if (cond.get("chargeType") == charge_type and 
            cond.get("direction") == direction):
            # 如果有柜型匹配则优先
            if container_size and cond.get("containerSizeType") == container_size:
                return cond.get("freetimeGrantInDays")
            elif not cond.get("containerSizeType"):
                return cond.get("freetimeGrantInDays")
    # 宽松匹配（不限柜型）
    for cond in (dnd_conditions or []):
        if (cond.get("chargeType") == charge_type and 
            cond.get("direction") == direction):
            return cond.get("freetimeGrantInDays")
    return None

def date_to_weekday(date_str):
    """日期字符串转星期几"""
    if not date_str:
        return None
    try:
        # 尝试多种格式
        for fmt in ["%Y-%m-%dT%H:%M:%S", "%Y-%m-%d", "%d-%b-%Y"]:
            try:
                dt = datetime.strptime(date_str, fmt)
                return dt.strftime("%a")  # Mon, Tue, Wed...
            except ValueError:
                continue
    except:
        pass
    return None

def calculate_frequency(schedules, carrier_code):
    """计算某承运商每周航次频率"""
    carrier_sailings = [s for s in schedules if s.get("carrierCode") == carrier_code]
    if not carrier_sailings:
        return 1
    # 统计4周内的航次数，除以4
    count = len(carrier_sailings)
    return max(1, round(count / 4))

def get_transhipment_port(offer):
    """获取中转港"""
    via_pol = offer.get("productOffer", {}).get("viaPol", "")
    via_pod = offer.get("productOffer", {}).get("viaPod", "")
    if via_pod:
        return via_pod
    if via_pol:
        return via_pol
    return "-"


# ============================================================
# 主流程：API 数据 → Excel 行
# ============================================================

def process_route(client, route, departure_date):
    """
    处理单条航线：调用 API → 转换为 Excel 行列表
    每个承运商一行
    """
    rows = []
    
    # 1. 搜索费率
    rate_data = client.search_fcl_rates(
        route["pol_code"], route["pod_code"], departure_date
    )
    
    # 2. 搜索船期
    schedule_data = client.search_schedules(
        route["pol_code"], route["pod_code"], departure_date
    )
    schedules = schedule_data.get("schedules", [])
    
    # 3. 遍历每个 offer（每个承运商一行）
    offers = rate_data.get("offers", [])
    
    for i, offer in enumerate(offers):
        product_offer = offer.get("productOffer", {})
        product_price = offer.get("productPrice", {})
        charges = product_price.get("charges", [])
        dnd = product_price.get("dndConditions", [])
        
        carrier_name = product_offer.get("carrierName", "")
        carrier_scac = product_offer.get("carrierScac", "")
        
        # 从船期中找到该承运商的信息
        carrier_schedule = None
        for s in schedules:
            if s.get("carrierCode") == carrier_scac:
                carrier_schedule = s
                break
        
        # 提取截关日和 ETD
        cy_cutoff_day = None
        etd_day = None
        eta_day = None
        vessel_name = None
        
        if carrier_schedule:
            etd_day = date_to_weekday(carrier_schedule.get("fromLocation", {}).get("departure"))
            eta_day = date_to_weekday(carrier_schedule.get("toLocation", {}).get("arrival"))
            
            details = carrier_schedule.get("scheduleDetails", [])
            if details:
                # 截关日
                deadlines = details[0].get("deadLines", [])
                for dl in deadlines:
                    if dl.get("code") == "CY_CUTOFF":
                        cy_cutoff_day = date_to_weekday(dl.get("date"))
                # 船舶
                transport = details[0].get("transport", {})
                vessel = transport.get("vessel", {})
                vessel_name = vessel.get("name", carrier_name)
        
        # 构建 Excel 行
        row = {
            "Port Of Loading": route["pol_name"] if i == 0 else "",
            "Port Of Discharge": route["pod_name"] if i == 0 else "",
            "Shipping Calendar Control": "",
            "WisE Shipping Route ID": route["wise_id"] if i == 0 else "",
            "WisE Shipping Route Desc": route["wise_desc"] if i == 0 else "",
            "Forecast for 6 months": route["forecast"] if i == 0 else "",
            "Port Of Loading (2)": route["pol_name"],
            "Port Of Discharge (2)": route["pod_name"],
            "Carriers": carrier_name,
            "Final Nominated Carrier": "",  # 需人工决策
            "Current Selling (20ft)": "",   # 上期数据
            "Current Selling (40ft)": "",   # 上期数据
            "New Selling (20ft)": extract_rate_by_container(charges, "20GP"),
            "New Selling (40ft)": extract_rate_by_container(charges, "40GP"),
            "Freight condition (Sales)": product_price.get("remarks", ""),
            "Transit day": product_price.get("transitTimeInDays", ""),
            "Frequency weekly": calculate_frequency(schedules, carrier_scac),
            "Transhipment Port": get_transhipment_port(offer),
            "Other's Vessel/Provider": vessel_name or carrier_name,
            "CY Closed": cy_cutoff_day or "",
            "Day of ETD from POL": etd_day or "",
            "Start Depart from POL": "0",
            "Duration POD to inland": eta_day or "",
            "Demurrage (POL)": extract_dnd(dnd, "Demurrage", "Export") or "-",
            "Detention (POL)": extract_dnd(dnd, "Detention", "Export") or "-",
            "Combined DEM+DET (POL)": extract_dnd(dnd, "Storage", "Export") or "-",
            "Demurrage (POD)": extract_dnd(dnd, "Demurrage", "Import") or "-",
            "Detention (POD)": extract_dnd(dnd, "Detention", "Import") or "-",
            "Combined DEM+DET (POD)": extract_dnd(dnd, "Storage", "Import") or "-",
            "Remarks": product_price.get("inclusions", ""),
            "TTAP Comment": "",   # 人工填写
            "Importer Comment": "",  # 人工填写
            "Exporter Comment": "",  # 人工填写
        }
        rows.append(row)
    
    return rows


# ============================================================
# 主程序
# ============================================================

def main():
    client = FreightifyClient()
    departure_date = "2026-07-15"  # 搜索日期
    
    all_rows = []
    
    for route in ROUTES:
        print(f"正在获取: {route['pol_code']} → {route['pod_code']}...")
        try:
            rows = process_route(client, route, departure_date)
            all_rows.extend(rows)
            print(f"  → 获取到 {len(rows)} 个承运商报价")
        except Exception as e:
            print(f"  → 错误: {e}")
    
    # 转为 DataFrame
    df = pd.DataFrame(all_rows)
    
    # 导出 Excel（带格式）
    output_path = "Freight_Summary_Auto_Generated.xlsx"
    df.to_excel(output_path, index=False, sheet_name="FCL V-V CIF")
    print(f"\n✅ 已生成: {output_path}")
    print(f"   共 {len(all_rows)} 行数据")

if __name__ == "__main__":
    main()
```

---

## 6. 数据来源分类总结

### 哪些字段 API 能自动填充？哪些需要人工？

```
┌─────────────────────────────────────────────────────────────────┐
│                    数据来源分类                                    │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  🤖 API 自动获取（19个字段）                                     │
│  ├── Carriers (承运商名称)                                       │
│  ├── New Selling 20ft (新费率)                                   │
│  ├── New Selling 40ft (新费率)                                   │
│  ├── Freight condition (附加条件)                                │
│  ├── Transit day (运输天数)                                      │
│  ├── Frequency weekly (每周频率)                                 │
│  ├── Transhipment Port (中转港)                                  │
│  ├── Other's Vessel/Provider (实际船公司)                        │
│  ├── CY Closed (截关日)                                         │
│  ├── Day of ETD from POL (出港日)                                │
│  ├── Duration POD to inland (ETA)                               │
│  ├── Demurrage POL (滞期费-装货港)                               │
│  ├── Detention POL (滞箱费-装货港)                               │
│  ├── Combined DEM+DET POL                                       │
│  ├── Demurrage POD (滞期费-卸货港)                               │
│  ├── Detention POD (滞箱费-卸货港)                               │
│  ├── Combined DEM+DET POD                                       │
│  ├── Remarks (备注)                                             │
│  └── Start Depart from POL (固定值 0)                           │
│                                                                 │
│  📋 本地配置/WisE系统（8个字段）                                  │
│  ├── Port Of Loading (装货港名称)                                │
│  ├── Port Of Discharge (卸货港名称)                              │
│  ├── Shipping Calendar Control                                  │
│  ├── WisE Shipping Route ID                                     │
│  ├── WisE Shipping Route Description                            │
│  ├── Forecast for 6 months                                      │
│  ├── Current Selling 20ft (上期数据)                             │
│  └── Current Selling 40ft (上期数据)                             │
│                                                                 │
│  👤 人工决策/输入（4个字段）                                      │
│  ├── Final Nominated Carrier (最终选定)                          │
│  ├── TTAP Comment (物流部门评论)                                 │
│  ├── Importer Comment (进口方评论)                               │
│  └── Exporter Comment (出口方评论)                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘

自动化率: 19/31 = 61%
半自动化率: (19+8)/31 = 87% (本地配置可自动填入)
需人工: 4/31 = 13%
```

---

## 7. 执行计划

| 阶段 | 工作内容 | 耗时 | 前置条件 |
|------|----------|------|----------|
| **Phase 0** | 注册 Freightify 7天试用 + 申请 API Sandbox | 1天 | 无 |
| **Phase 1** | 在 Sandbox 中测试 `/v1/prices` 和 `/v1/schedules` | 2-3天 | Sandbox 权限 |
| **Phase 2** | 验证我们的航线是否有数据返回 | 1天 | Phase 1 |
| **Phase 3** | 开发完整 Python 脚本（上述代码） | 3-5天 | Phase 2 验证通过 |
| **Phase 4** | 与现有 Excel 对比验证数据准确性 | 2天 | Phase 3 |
| **Phase 5** | 集成到 ETL Pipeline，定期自动执行 | 2-3天 | Phase 4 |

### Phase 1 验证清单（Sandbox 测试）

在 Sandbox 中重点验证：

```
□ /v1/prices?mode=FCL&originPort=CNDLC&destinationPort=THLCH
  → 是否返回 OOCL, MAERSK, RCL 等承运商？
  → charges 中是否区分 20GP 和 40GP？
  → dndConditions 是否包含 POL 和 POD 的 DnD？

□ /v1/prices?mode=FCL&originPort=CNNSA&destinationPort=IDJKT
  → 是否返回 WAN HAI, SITC, ONE, EVERGREEN？
  → 费率是否与我们现有 Excel 数据接近？

□ /v1/schedules?origin=CNNSA&destination=THLCH
  → 是否返回截关日 (CY_CUTOFF)？
  → 是否返回船舶名称和航次号？
  → 频率是否可以从结果中计算？

□ /v1/sea-ports?countryCode=CN&mode=SEA-FCL
  → 确认 Dalian/Nansha/Shanghai 的 UN/LOCODE

□ /v1/carriers
  → 确认承运商 SCAC 代码映射
```

---

## 8. 注意事项 & 风险

| 风险 | 影响 | 应对措施 |
|------|------|----------|
| API 返回的承运商与 Excel 中不完全一致 | 部分行无数据 | 建立承运商别名映射表 |
| DnD 条件格式与 Excel 不同 | Combined 字段可能缺失 | 用 Demurrage + Detention 计算 |
| 费率中 EFS 是否包含在 All-in 中 | 金额对不上 | 检查 charges 明细，分别处理 |
| 某些航线 API 无覆盖 | 该航线无数据 | 保留人工录入通道 |
| Token 过期（1200秒） | 批量查询中断 | 自动刷新机制 |
| 500次/月限制 | 超限后无法查询 | 我们约需 60次/月，充足 |

---

## 总结

**用 Freightify API 可以自动化 Excel 中 61% 的字段填充**，加上本地配置数据可达 87%。仅 4 个字段（最终选定承运商 + 3个评论）需要人工输入。

**最关键的下一步：在 Sandbox 中验证我们的航线是否有数据返回，以及数据质量是否与现有 Excel 一致。**
