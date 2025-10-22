"""
Company Info Fetcher
--------------------
Fetches company names and their nature of business (SIC descriptions)
from the UK Companies House API and exports results to an Excel file.

Author: Maximus Okumu
GitHub: https://github.com/<your-username>
License: MIT
"""

# === Step 1: Install dependencies (only needed once) ===
# pip install requests pandas openpyxl

import os
import requests
import pandas as pd
from time import sleep
from io import StringIO

# === Step 2: API Key (Keep this PRIVATE) ===
# ❗ DO NOT hardcode your key in the code you publish.
# Set it in your terminal before running:
#   export CH_API_KEY="your_real_api_key"
API_KEY = os.getenv("CH_API_KEY", "")
if not API_KEY:
    raise ValueError("Please set your Companies House API key as an environment variable named CH_API_KEY")

# === Step 3: Company names list ===
companies = [
    "Example Company one",
    "Example Company two",
    "Example Company three",
    # ... add more companies here ...
]

# === Step 4: Download and map SIC codes ===
SIC_CSV_URL = "https://datahub.io/core/uk-sic-2007-condensed/_r/-/data/uk-sic-2007-condensed.csv"

try:
    r = requests.get(SIC_CSV_URL, timeout=20)
    r.raise_for_status()
    df_sic = pd.read_csv(StringIO(r.text))

    # Identify likely columns for code and description
    code_col = next((c for c in df_sic.columns if "code" in c.lower()), df_sic.columns[0])
    desc_col = next((c for c in df_sic.columns if any(x in c.lower() for x in ["desc", "activity", "title"])), df_sic.columns[1])

    def normalize(code):
        if pd.isna(code): return None
        digits = "".join(ch for ch in str(code) if ch.isdigit())
        return digits.lstrip("0") if digits else str(code).strip()

    sic_map = {normalize(row[code_col]): str(row[desc_col]).strip() for _, row in df_sic.iterrows() if normalize(row[code_col])}
except Exception as e:
    print("⚠️ Could not download or parse SIC mapping CSV:", e)
    sic_map = {}

# === Step 5: Convert SIC codes to readable descriptions ===
def sic_codes_to_descriptions(sic_list):
    if not sic_list:
        return "No SIC info"
    descriptions = []
    for code in sic_list:
        code_norm = "".join(ch for ch in str(code) if ch.isdigit()).lstrip("0")
        desc = sic_map.get(code_norm, f"Unknown activity (SIC {code})")
        descriptions.append(desc)
    return ", ".join(sorted(set(descriptions)))

# === Step 6: Fetch company info from Companies House API ===
def fetch_company_info(company_name):
    try:
        search_url = "https://api.company-information.service.gov.uk/search/companies"
        resp = requests.get(search_url, params={"q": company_name}, auth=(API_KEY, ""), timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        return {"Company Name": company_name, "Nature of Business": f"Search error: {e}"}

    items = data.get("items", [])
    if not items:
        return {"Company Name": company_name, "Nature of Business": "Not found"}

    company_number = items[0].get("company_number")
    if not company_number:
        return {"Company Name": company_name, "Nature of Business": "No company number"}

    try:
        details_url = f"https://api.company-information.service.gov.uk/company/{company_number}"
        dresp = requests.get(details_url, auth=(API_KEY, ""), timeout=20)
        dresp.raise_for_status()
        details = dresp.json()
    except Exception as e:
        return {"Company Name": company_name, "Nature of Business": f"Details error: {e}"}

    sic_codes = details.get("sic_codes", [])
    nature_text = sic_codes_to_descriptions(sic_codes)
    official_name = details.get("company_name", company_name)

    return {"Company Name": official_name, "Nature of Business": nature_text}

# === Step 7: Loop through and collect results ===
results = []
for idx, company in enumerate(companies, start=1):
    print(f"[{idx}/{len(companies)}] Fetching: {company}")
    info = fetch_company_info(company)
    results.append(info)
    sleep(1)  # avoid rate limiting

# === Step 8: Save to Excel ===
df = pd.DataFrame(results)
df.to_excel("company_info.xlsx", index=False)
print("\n✅ Done — saved results to company_info.xlsx")
