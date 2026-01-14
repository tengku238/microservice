import requests

services = {
    "MS1 (SiteA)": "http://localhost:5051/cars",
    "MS2 (SiteA)": "http://localhost:5052/cars",
    "MS3 (SiteB)": "http://localhost:5053/cars"
}

print("--- DIAGNOSA DATABASE MICROSERVICE ---")
for name, url in services.items():
    try:
        r = requests.get(url, timeout=2)
        data = r.json()
        print(f"{name}: {len(data)} Records found.")
        if len(data) > 0:
            ids = [str(i['id']) for i in data]
            print(f"   IDs: {', '.join(ids)}")
    except:
        print(f"{name}: OFFLINE")