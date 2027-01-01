# racunanje od trenutnog kruga do kraja, koriste ga i preostalo.py i radnik
import os
import worker as w

def gubitak(plan, s, staza, temp, sc):
    toplina = temp / 30.0
    habanje = staza["track_abrasiveness"] / 3.0
    wear = 0.5 + 0.5 * toplina * habanje
    guma, starost, ukupno = s["guma"], s["starost"], 0.0
    stop = plan
    for krug in range(s["krug"], s["ukupno"] + 1):
        ukupno += w.PACE_DELTA[guma] + w.DEGRADATION_PER_LAP[guma] * toplina * habanje * starost
        preko = starost - w.CLIFF_LAP[guma] / wear
        if preko > 0:
            ukupno += w.CLIFF_PENALTY * preko
        starost += 1
        if stop and (krug == stop[0] or (krug in sc and krug >= stop[0] - w.SC_WINDOW)):
            ukupno += staza["pit_loss_seconds"] * (w.SC_PIT_FACTOR if krug in sc else 1)
            guma, starost, stop = stop[1], 0, None
    return ukupno

# kisa, sve brojke su moje procene
RAST, MAKS = float(os.environ.get("RAST", 0.4)), 8.0           # suva guma po mokrom: gubitak po krugu raste sa svakim krugom kise
INTER_MOKRO, INTER_SUVO = 2.0, 3.0

def gubitak_kisa(p, s, staza, temp, sc, kraj, mokro, vec_dve):
    toplina = temp / 30.0
    habanje = staza["track_abrasiveness"] / 3.0
    wear = 0.5 + 0.5 * toplina * habanje
    guma, starost, ukupno, menjao = s["guma"].lower(), s["starost"], 0.0, False
    for krug in range(s["krug"], s["ukupno"] + 1):
        pada = krug < kraj
        ukupno += w.PACE_DELTA[guma] + w.DEGRADATION_PER_LAP[guma] * toplina * habanje * starost
        ukupno += w.CLIFF_PENALTY * max(starost - w.CLIFF_LAP[guma] / wear, 0)
        if pada:
            ukupno += INTER_MOKRO if guma == "intermediate" else min(RAST * (mokro + krug - s["krug"]), MAKS)
        elif guma == "intermediate":
            ukupno += INTER_SUVO
        starost += 1
        if krug == s["ukupno"]:
            break
        nova = None
        if pada and guma != "intermediate" and p is not None and krug >= p:
            nova = "intermediate"
        elif not pada and guma == "intermediate":
            nova = "soft" if s["ukupno"] - krug <= 20 else "medium"
        if nova:
            ukupno += staza["pit_loss_seconds"] * (w.SC_PIT_FACTOR if krug in sc else 1)
            guma, starost, menjao = nova, 0, True
    if not menjao and not vec_dve:
        ukupno += staza["pit_loss_seconds"]  # ipak mora drugi stop zbog pravila
    return ukupno

