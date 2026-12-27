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
