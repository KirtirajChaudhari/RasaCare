"""
find_wayback_urls.py — Use CDX API to locate actual Wayback Machine snapshots
for carakasamhitaonline.com pages.
"""
import sys
import json
import requests

LOG = "wayback_search_log.txt"
log_file = open(LOG, "w", encoding="utf-8")
sys.stdout = log_file
sys.stderr = log_file

# Pages that failed in the first run + alternate slug attempts
PAGES_TO_FIND = [
    # Original slugs
    "Vatarakta",
    "Sthoulya",
    "Amlapitta",
    "Mutrakrichra",
    "Ashmari_Chikitsa",
    "Kamala",
    "Raktagata_Vata",
    "Sandhigata_Vata",
    # Alternate slugs (some pages use _Chikitsa suffix or different spelling)
    "Vatarakta_Chikitsa",
    "Sthoulya_Chikitsa",
    "Medoroga",           # alternate for obesity
    "Amlapitta_Chikitsa",
    "Mutrakrichra_Chikitsa",
    "Ashmari",
    "Kamala_Chikitsa",
    "Yakritodara",        # alternate for fatty liver
    "Sandhigata_Vata_Chikitsa",
    "Sandhigatavata",
    "Raktagata_Vata_Chikitsa",
    "Raktavata",
    # Additional useful pages
    "Prameha",            # without _Chikitsa 
    "Amavata_Chikitsa",
    "Vata_Vyadhi",        # general vata disorders
    "Pathya_Apathya",     # might be a dedicated page
]

CDX_URL = "https://web.archive.org/cdx/search/cdx"

results = {}

for slug in PAGES_TO_FIND:
    url = f"https://carakasamhitaonline.com/index.php/{slug}"
    try:
        resp = requests.get(CDX_URL, params={
            "url": url,
            "output": "json",
            "limit": 3,
            "filter": "statuscode:200",
            "fl": "timestamp,original,statuscode,length",
        }, timeout=15)
        
        if resp.status_code == 200:
            data = resp.json()
            if len(data) > 1:  # first row is header
                latest = data[-1]
                ts = latest[0]
                wayback_url = f"https://web.archive.org/web/{ts}/{url}"
                results[slug] = {
                    "found": True,
                    "timestamp": ts,
                    "wayback_url": wayback_url,
                    "size": latest[3] if len(latest) > 3 else "?",
                }
                print(f"FOUND: {slug} -> ts={ts}, size={latest[3] if len(latest) > 3 else '?'}")
            else:
                results[slug] = {"found": False}
                print(f"NOT FOUND: {slug}")
        else:
            results[slug] = {"found": False, "error": f"HTTP {resp.status_code}"}
            print(f"ERROR: {slug} -> HTTP {resp.status_code}")
    except Exception as e:
        results[slug] = {"found": False, "error": str(e)}
        print(f"ERROR: {slug} -> {e}")

# Write results JSON
with open("wayback_urls.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

print(f"\nTotal pages searched: {len(PAGES_TO_FIND)}")
found_count = sum(1 for v in results.values() if v.get("found"))
print(f"Found on Wayback: {found_count}")
print(f"\nResults saved to wayback_urls.json")
log_file.close()
