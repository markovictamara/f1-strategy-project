# F1 Strategy Project

Kad stati u boks i koje gume staviti? Ovaj sistem to pokušava da odgovori tako što proba 38.472 strategije i svaku „provoza“ kroz 200 simuliranih trka (Monte Carlo, to jest mnogo ponavljanja sa nasumičnim događajima). Pošto je to dosta računanja za jednog, posao deli više radnika.

Rađeno za predmet **Distribuirani računarski sistemi**. Nastao je iz mog ranijeg DRS projekta (bezbednosno testiranje WiFi mreža): arhitektura je ostala, a tema je sad mnogo brža.

![Dashboard](docs/dashboard.png)

## Kako radi

```
            MASTER (FastAPI)  <-->  Redis
          deli posao, prati radnike,
             skuplja rezultate
                     |
              REST (HTTP/JSON)
           +---------+---------+
        worker1   worker2     ...
```

- **Master** deli strategije na delove od po 200.
- **Radnik** sam traži posao, izračuna ga i vrati 5 najboljih strategija iz svog dela.
- **Redis** je baza u kojoj master drži poslove i radnike. Radnici je ne diraju direktno.
- Ako se radnik ne javi duže od **30 s**, master ga proglašava mrtvim i njegov posao dobija neko drugi.

Sve strategije voze istih 200 trka (isti seed), da poređenje bude pošteno. Ne bi bilo fer da jedna dobije kišu i haos, a druga mirnu nedelju.

## Model

Računa se **izgubljeno vreme** u sekundama, ne ukupno vreme trke. Manje je bolje.

- 1 do 3 stopa, u koracima od 5% trke, stint najmanje 10%, bar dve različite smese
- gume se troše, brže na abrazivnijim stazama i po vrućini
- medium je 0,5 s po krugu sporiji od softa, a hard 1,0 s
- „cliff“: posle 20 (soft), 32 (medium) ili 45 krugova (hard) guma naglo slabi, a temperatura i habanje pomeraju tu granicu
- safety car je verovatniji na početku trke, traje 1 do 2 kruga i pit je tada duplo jeftiniji

- kiša pada nekoliko krugova zaredom, pa se ulazi po intermediate ili wet gume

### Šta je stvarno, a šta procena

Dužine staza i broj krugova su upoređeni sa javnim izvorima. Vreme u boksu i abrazivnost nisu dodatno provereni. Razlike među gumama, cliff, kiša i pit pod safety carom su **moje procene**.

## Pokretanje

Treba: macOS, Podman, Python 3. Iz foldera projekta:

```bash
podman machine init --cpus 6    # samo prvi put
podman machine start
podman network create f1-net    # samo prvi put
python3 generate.py             # pravi data/strategies_all.json
mkdir -p data/redis-data data/replay
sed -i '' "s|/Users/tamara/Desktop/F1|$(pwd)|g" quadlet/*.container
podman build -t f1-master master/
podman build -t f1-worker worker/
podman machine ssh "mkdir -p ~/.config/containers/systemd && cp $(pwd)/quadlet/*.container ~/.config/containers/systemd/ && systemctl --user daemon-reload && systemctl --user start f1-redis f1-master f1-worker1 f1-worker2"
```

Dashboard: `http://localhost:8000/dashboard/`, replay trke: `http://localhost:8000/dashboard/replay.html`.

```bash
python3 sim.py monaco 28 0.2 sve      # zadati uslovi
python3 sim.py monaco uzivo sve       # trenutno vreme na stazi (Open-Meteo)
```

## Prava trka (OpenF1)

```bash
python3 replay_preuzmi.py 2024 "United Kingdom" silverstone_2024
python3 replay.py silverstone_2024 44                  # krug po krug
python3 preostalo_master.py silverstone_2024 44 22     # šta dalje od 22. kruga
python3 replay_pripremi.py silverstone_2024 44         # saveti za replay stranicu
```

Posle `replay_pripremi.py` treba ponovo napraviti sliku mastera.

## Učenje iz podataka

Linearna regresija procenjuje trošenje guma iz pravih krugova, svaki radnik jednu trku:

```bash
python3 replay_preuzmi.py 2024 "Bahrain" bahrain_2024
python3 replay_preuzmi.py 2024 "Spain" spain_2024
python3 replay_preuzmi.py 2024 "Hungary" hungary_2024
python3 replay_preuzmi.py 2024 "Japan" japan_2024
python3 uci_master.py bahrain_2024 spain_2024 hungary_2024 japan_2024
```

Naučene vrednosti nisu dale bolje slaganje na trci koju model nije video, pa su samo opcija (`NAUCENO=1`).

## Merenja

Monako, 28 °C, kiša 20%, Podman mašina sa 6 CPU (MacBook Air M1). Svako vreme mereno jednom.

| Radnika | Vreme | Ubrzanje |
|---|---|---|
| 2 | 124 s | 1,00× |
| 4 | 101 s | 1,23× |
| 6 | 79 s | 1,57× |

Svaki put isti pobednik: **M60-S40** (medium pa soft, jedan stop), 71,96 s izgubljeno.

Ubrzanje je daleko od idealnih 3×. Pretpostavljam da je razlog to što deo posla pada na štedljiva jezgra M1 čipa, ali to nisam dokazala.

**Kill-test:** od 6 radnika ugasila sam 2 usred posla. Posao se završio za 100 s, s istim rezultatom. Detalji su u `MERENJA.md`.

## Mape staza

Mape su sa Wikimedia Commons. Autori i licence su u [`master/static/tracks/CREDITS.md`](master/static/tracks/CREDITS.md). Skida ih `skini_staze.py`.

## Šta je sledeće

- bolji model trošenja guma, naučen iz više trka
- provera vremena u boksu i abrazivnosti
- pravila za 2027. kao poseban izbor sezone

## Autor

Tamara Marković
