# upotreba: python3 vreme.py monaco
# vraca trenutnu temperaturu vazduha i sansu za kisu na stazi
import json, sys
from urllib.request import urlopen

def vreme(staza):
    s = json.load(open(f"data/tracks/{staza}.json"))
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={s['lat']}&longitude={s['lon']}"
           "&current=temperature_2m&hourly=precipitation_probability&forecast_hours=1")
    d = json.load(urlopen(url, timeout=10))
    return d["current"]["temperature_2m"], d["hourly"]["precipitation_probability"][0] / 100

if __name__ == "__main__":
    print(vreme(sys.argv[1]))
