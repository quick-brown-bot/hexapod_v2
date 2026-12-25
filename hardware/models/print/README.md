# Plan druku: nowe nogi i pokrywa v7

17 płyt, razem ok. **48,5 h** druku i **1,32 kg** filamentu. Czasy i masy są z PrusaSlicera 2.9.8 (CORE One, dysza HF 0,4).
Nic z tego nie było jeszcze drukowane.

Każdy plik `.3mf` ma już ułożone części i ustawienia każdej z nich (perymetry, wypełnienie, podpory). Otwórz go, wybierz swój filament i potnij.
**Nie obracaj ud** (`Femur_v3`): mają ustawiony kierunek mostków.

![układ płyt](plyty.png)

## Filament
| Materiał | Ile | Na co |
|---|---|---|
| PETG ciemny | ok. 990 g | nogi, pokład, korpus, głowa, panele. **To cała szpula 1 kg, miej drugą** |
| PETG jasny | ok. 290 g | łuski, osłony goleni, pokrywki ud |
| TPU 95A lub miększy | ok. 45 g | buty. Wysusz przed drukiem |
| czarny błyszczący / kolor akcentu | 4 g | wizjer / obwódki oczu |

PETG albo ASA, nie PLA. Pliki są na PETG: do ASA zmień profil i potnij od nowa.

## Etap 1: próby (ok. 6 h)
- [ ] **01_proba_lozysk** - ciemny, 18 min, 5 g
- [ ] **02_but_probny_TPU** - TPU, 46 min, 7 g
- [ ] **03_noga1_ciemne** - ciemny, 4 h 17 min, 120 g (goleń, udo, 2 zawiasy)
- [ ] **04_noga1_jasne** - jasny, 46 min, 18 g (pokrywka uda, osłona goleni)

Najpierw 01. Płyty 03 nie puszczaj, dopóki łożysko nie pasuje.

**Sprawdź, zanim pójdziesz dalej:**
- [ ] Łożysko 693ZZ wchodzi z mocnym naciskiem w otwór z 2 nacięciami (8,05 mm) i lekko się kręci. Jeśli lepszy jest inny otwór: zmień `FIT` w
      makrze `joint/v1`, wygeneruj części i zrób płyty od nowa.
- [ ] Wkładka M3 siedzi prosto w czwartym otworze.
- [ ] But wchodzi na goleń i nie lata.
- [ ] Udo: dno kieszeni na serwo (drukowane jako mostek) nie zwisa, serwo wchodzi do końca. Slicer ostrzega tu o mostkach (do 25 mm). Jeśli wyjdzie
      źle: połóż udo ścianą w dół i włącz podpory od stołu (+8 min, ale gorsza powierzchnia na zewnątrz).
- [ ] Pokrywka uda zaskakuje na oba zaczepy, przewód kolana mieści się w kanale.
- [ ] Goleń: 6 kg w bok na stopie ugina ją o ok. 3 mm, bez pęknięć.
- [ ] Złożona noga rusza się w całym zakresie, oplot przy biodrze o nic nie zahacza.

## Etap 2: pozostałe 5 nóg (ok. 28,5 h)
- [ ] **05_nogi_ciemne_a** - ciemny, 8 h 20 min, 207 g (3 golenie, 4 zawiasy)
- [ ] **06_nogi_ciemne_b** - ciemny, 8 h 5 min, 224 g (2 golenie, 2 uda, 3 zawiasy)
- [ ] **07_nogi_ciemne_c** - ciemny, 5 h 3 min, 168 g (3 uda, 3 zawiasy)
- [ ] **08_nogi_jasne** - jasny, 3 h 27 min, 88 g (5 osłon goleni, 5 pokrywek)
- [ ] **09_buty_TPU** - TPU, 3 h 33 min, 35 g (5 butów)

05 i 06 nadają się na noc.

## Etap 3: pokrywa v7 (ok. 14 h)
Nie zależy od nóg, można ją drukować wcześniej.

- [ ] Przed płytami 14 i 15: przyłóż Jetsona do podpór z płyty 13. Otwory i wentylator są odczytane ze zdjęć (+/- 2 mm).
- [ ] **10_poklad** - czarny lub ciemny, 3 h 16 min, 111 g
- [ ] **11_korpus** - ciemny, 1 h 43 min, 38 g
- [ ] **12_panele_dystanse** - ciemny, 1 h 20 min, 37 g (panele i 10 dystansów)
- [ ] **13_glowa_jetson_kamery** - ciemny, 2 h 37 min, 78 g (głowa, podpory Jetsona, przegroda, uchwyt kamer)
- [ ] **14_luska_tyl** - jasny, 2 h 21 min, 93 g
- [ ] **15_luska_przod** - jasny, 2 h 35 min, 92 g
- [ ] **16_wizjer** - czarny błyszczący, 7 min, 3 g
- [ ] **17_obwodki_oczu** - kolor akcentu, 3 min, 1 g

Po płytach 10 i 11 przymierz jedno do drugiego i do górnej płyty robota, zanim puścisz łuski.

## Uwagi
- **Pokład i korpus zajmują prawie cały stół** (244 i 243 mm z 250). Umyj stół, nie dodawaj brimu.
- **Obie łuski** drukuj na tej samej blasze i z tej samej szpuli, najlepiej razem z osłonami goleni i pokrywkami, żeby odcień był ten sam.
- **Podpory** mają tylko golenie i głowa. W goleni wyczyść z nich otwory na śruby i gniazdo łożyska.
- **Goleni nie odwracaj** na drugi bok, choć radzi tak `tibia/v3`: wersja z łożyskiem ma z tej strony wypustkę i nie leży płasko.
- **TPU:** PrusaSlicer nie ma profilu FLEX dla dyszy HF, plik łączy profil 0,4 z limitem 2,5 mm³/s. Płyta 02 to sprawdza.
- Górnej płyty robota nie drukuj od nowa: rozwierć 6 otworów na osie bioder do 4 mm i 10 otworów pokładu do 3,4 mm.

Łożyska, śruby, wkładki i montaż: `joint/v1`, `tibia/v3`, `foot/v2`, `cover/v7`. Po zmianie dowolnego makra pliki `.3mf` są nieaktualne.
