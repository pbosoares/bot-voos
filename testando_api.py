import requests

API_KEY = "SUA_CHAVE_SERPAPI"
url = "https://serpapi.com/search"
params = {
    "engine": "google_flights",
    "departure_id": "OPO",
    "arrival_id": "GIG",
    "outbound_date": "2026-04-27",
    "return_date": "2026-05-11",
    "currency": "EUR",
    "hl": "pt",
    "api_key": API_KEY,
}

resp = requests.get(url, params=params)
print(resp.status_code)
print(resp.text)