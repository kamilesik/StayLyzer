# Archiwum skryptów (nie źródło prawdy)

Skrypty, którymi w sesji na claude.ai powstawał prototyp `Narzedzie.dc.html` i łatka strony głównej v16.
Odwołują się do plików tymczasowych w `/tmp` (`narz_v3.html`, `tooldata4.json` itd.), które nie istnieją poza tamtą sesją.
Źródłem prawdy są pliki w `../prototyp/`. Zostawione do wglądu (np. jak zbudowano dane `D`, jak testowano logikę w Node, jak robiono podgląd w emulatorze).
- `gen_narz12.py` — generator narzędzia (stan v12), `__DATA__` podmieniane na `../dane-demo/tooldata4.json`
- `patch11.py`, `patch12.py` — łatki v11 i v12
- `t11.js`, `t12.js` — testy logiki w Node (atrapa DCLogic)
- `look9.py` — podgląd w emulatorze artefaktu
- `patch_main_v16.py` — łatka strony głównej v16 (ikony-ilustracje w hero)
