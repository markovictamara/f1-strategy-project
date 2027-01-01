Pustila sam python3 sim.py monaco 28 0.2 sve
i podman - dodala sam jos 2 cpu
svako vreme je mereno 1x

-------------------------
2 radnika - 124s
4 radnika - 101s
6 radnika - 79s
-------------------------

naravno posle svakog je rezultat bio isti - M60-S40 i gubitak 71.96s od idealnog

odradila kill test - prvo radnik 6 pa 5, provera heartbeat mehanizma - zaista se posle 30s proglasavaju mrtvima - stoperica ne laze
u sustini taj posao je bio zavrsen sa istim rezultatom ali je vreme sprovodjenja posla bilo 100s

## Testovi otpornosti (31.12, 2 radnika, gasenje posle 40 s)

| Sta gasim | Sta se desilo |
|---|---|
| Redis, bez AOF | sve se vratilo, ali posao izgubljen |
| Redis, sa AOF | posao ostao, zaglavio se na 191/193 |
| (popravka register_worker) | zaglavljeni posao se zavrsio |
| master | posao zavrsen za 155 s, isti pobednik M60-S40 |

## Pravo vreme na stazi (31.12, uzivo)

vreme.py radi za sve 24 staze.

| Staza | Vreme | Najbolja | Gubitak | Trajanje |
|---|---|---|---|---|
| Velika Britanija | 4.3 C, kisa 8% | M35-S65 | 38.65 s | 94 s |
| Brazil | 29.6 C, kisa 78% | S35-M30-S35 | 87.97 s | 115 s |

Napomena: model jos ne bira gume za kisu.

## Gume za kisu (31.12)

| Test | Najbolja | Gubitak | Trajanje |
|---|---|---|---|
| Monako 15.2 C, bez kise (kontrola) | M55-S45 | 56.67 s | 164 s |
| Brazil 29.6 C, kisa 78% | S35-S35-M30 | 91.0 s | 168 s |

## Ubrzanje modela sa kisom (1.1.2027)

| Posao | Pre | Posle |
|---|---|---|
| Monako 15.2 C, bez kise | 160 i 168 s | 143 s |
| Brazil 29.6 C, kisa 78% | 168 s | 144 s |

Rezultati su isti pre i posle. Ranije merenje od 115 s nije dostignuto.

## Od trenutnog kruga preko radnika (1.1.2027, Silverstone 2024)

| Krug | Preporuka | Gubitak | Trajanje |
|---|---|---|---|
| 15 | boks 29 soft | 52.08 s | 7 s |
| 22 | inter na krugu 22 | 85.12 s | 10 s |

Isti rezultat kao lokalno racunanje.

## Ucenje trosenja guma, svaki radnik jedna trka (1.1.2027)

Trke 2024: Bahrein, Spanija, Madjarska, Japan. Medijana, trajalo 7 s.

| Po krugu starosti | Nauceno | Ranija procena |
|---|---|---|
| soft | 0.108 s | 0.08 s |
| medium | 0.085 s | 0.05 s |
| hard | 0.095 s | 0.03 s |

## Naucene vs procenjene gume (Silverstone 2024, nije koriscen za ucenje)

| Pogled sa kruga | Procene | Naucene (NAUCENO=1) |
|---|---|---|
| 15 (suvo) | stop na 29 | stop na 27 |
| 19 (kisa) | inter na 21 | inter na 19 |
| 22 i 25 (kisa) | odmah | odmah |

Naucene vrednosti nisu pokazale bolje slaganje, pa ostaju samo kao opcija.
