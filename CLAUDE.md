# BRMS – Boot Remote Monitoring Systeem

Klein, betrouwbaar systeem om de boot in de winter op afstand te monitoren: temperatuur,
luchtvochtigheid, accu, walstroom, zonnepaneel, bilge en (later) een IP-camera.
Metingen worden lokaal opgeslagen; toegang van thuis via VPN (Tailscale).
Het systeem draait maanden **onbeheerd**: betrouwbaarheid en eenvoud gaan boven features.

## Ontwerpprincipes
- Eigen Python-code, géén Home Assistant (te zwaar, updates kunnen iets breken).
- Zo min mogelijk afhankelijkheden; alles lokaal, geen cloud nodig voor de kernfunctie.
- Zoveel mogelijk draadloze sensoren (Bluetooth LE, wifi) om bedrading te vermijden.
- Robuust tegen stroomuitval: herstart vanzelf, geen datacorruptie (SQLite met WAL).
- Weinig schrijven naar opslag (flash).

## Hardware (status december 2026)
| Onderdeel | Keuze | Status |
|---|---|---|
| Computer | Raspberry Pi 4B (Pi 3B als testbank) | In bezit |
| OS | Raspberry Pi OS Lite 64-bit, headless, SSH met sleutel | — |
| Opslag | Raspberry Pi Flash Drive 256 GB (USB 3); tijdelijk SanDisk 32 GB USB-stick | In gebruik |
| Klok | Tijd via router (RUT241, operator time + NTP), zie ARCHITECTURE.md §4.2. DS3231 RTC-module optioneel (past niet zonder meer in behuizing) | DS3231 in bezit |
| Router | Teltonika RUT241 eSIM (4G Cat 4, 9–30 VDC, RutOS, 1 DI/1 DO, wifi 2,4 GHz); "Ping Reboot" aan, RMS uit | In bezit |
| Bluetooth | Ingebouwde BT van de Pi 4 (test thuis: ruim 20 m, ook door muren). USB-BLE-dongle met antenne alleen als het bereik aan boord tegenvalt | Voorlopig geen dongle |
| Sensoren Xiaomi | 3× Xiaomi Monitor 3 (MJWSD05MMC), pvvx-firmware, advertising **BTHome v2**. Vooronder + 2 achterkajuiten | In bezit; thuis getest met de Pi |
| Sensoren Ruuvi | 1× RuuviTag (4-in-1) hoofdkajuit; 2× RuuviTag Pro 3-in-1: motorruim en buiten (IP66: beschut ophangen) | In bezit; thuis getest met de Pi |
| Accu | Victron BMV-700 + VE.Direct Bluetooth Smart dongle (Instant Readout, `victron-ble`, encryptiesleutel uit VictronConnect) | In bezit |
| Zonnepanelen | 3 banken: 2× Victron BlueSolar MPPT 75/15 + VE.Direct Bluetooth Smart dongle, 1× SmartSolar MPPT 100/30 (ingebouwde BT). Winter: alleen 50 Wp aangesloten | In bezit |
| Lader/omvormer, walstroom | Victron MultiPlus 12/3000/120-16 (VE.Bus) + VE.Bus Smart dongle (Instant Readout, AC-ingang = walstroom). MK3-USB alleen voor configuratie | In bezit; dongle aan boord geïnstalleerd (december 2026) |
| Bilge | Shelly Plus Uni (12V), lokale API: spanning achter de bestaande vlotter = bilgepomp aan; geen tweede vlotter, later eventueel een waterdetector (ARCHITECTURE.md §5.2.4) | In bezit; getest |
| Kachel | 2× Shelly Plug M Gen3 (tussenstekker met energiemeting, wifi, lokale API), elk voor een elektrische kachel van 1500 W bij vorst; alleen met walstroom (ARCHITECTURE.md §5.2.6, §5.8) | In bezit; vanaf de Pi gecontroleerd |
| Camera | Voorlopig een binnencamera: Foscam FI9826W (RTSP, kan draaien en kantelen), altijd aan, met een netwerkkabel aan de RUT241: via wifi liep het videobeeld te ver achter. Buitencamera (wifi 2,4 GHz, RTSP/ONVIF, 12V) en de voeding daarvoor later (zie ARCHITECTURE.md §5.7) | Foscam in bezit |
| Voeding | 12V boordnet → zekering → BatteryProtect → DC-DC 12→5V 3A | In bezit; getest |

Energie: systeem ca. 11 W (~21 Ah/dag). Walstroom aanwezig maar kan wegvallen; accu overbrugt ca. 5 dagen.

## Netwerk en toegang
- Pi via ethernet aan RUT241 (wifi van router als reserve).
- Binnencamera (Foscam) ook met een netwerkkabel aan de RUT241, niet via wifi (ARCHITECTURE.md §5.7 punt 1).
- Mobiel internet zit achter CGNAT → **Tailscale** op de Pi (key expiry uit), subnet-route
  voor router en camera. Niets open op internet.
- Subnet-route (ingericht op de boot-Pi, november 2026): de Pi biedt het netwerk van de boot
  (het LAN van de router) aan in Tailscale. Router, camera en Shelly's zijn daarmee vanaf thuis
  rechtstreeks op hun eigen adres bereikbaar, ook in de browser. Voorwaarde: het thuisnetwerk
  gebruikt een ander adresbereik dan het netwerk van de boot. Inrichten: ARCHITECTURE.md §9.
- Geen noodingang buiten Tailscale om: Teltonika RMS wordt niet gebruikt (geen extra externe
  dienst) en het relais voor Pi-herstart via de router-uitgang is vervallen. Vangnet: de router
  herstart zichzelf ("Ping Reboot"), de Pi via de hardware-watchdog (ARCHITECTURE.md §7).
- Hostnaam Pi: `BRMS` (via Tailscale MagicDNS bereikbaar als `brms`).
- De Pi is vanaf de ontwikkel-pc bereikbaar met de SSH-alias `brms` (aanmelden met een sleutel).
  Gebruikersnaam, sleutel en adres staan in `~/.ssh/config` op de pc, niet in dit document. De alias
  wijst naar de Tailscale-naam van de Pi, niet naar een adres op het thuisnetwerk: de Pi hangt alleen
  met ethernet aan de RUT241. De wifi thuis is geen reserve meer en staat op de Pi uit: al het verkeer
  loopt over de mobiele verbinding van de router, net als aan boord.
- Mobiele verbinding van de RUT241: PDP type op alleen `IPv4`. Met `IPv4/IPv6` gaf het netwerk van
  de provider alleen IPv6 en kwam IPv4-verkeer niet door de router.

## Software-architectuur
Zie **ARCHITECTURE.md** – het ontwerpdocument is leidend voor architectuur, besluiten en open vragen.
Er wordt niets gebouwd dat daar niet in staat.

## Ontwikkelaanpak
- Ontwikkelen in PyCharm op Windows; testen op Pi 3B/Pi 4 thuis (zelfde OS).
- Code modulair: één module per sensortype (decoder/reader) + gemeenschappelijke opslag- en alarmlaag,
  zodat sensoren later makkelijk toe te voegen zijn.
- Eerst werkend en eenvoudig; daarna uitbreiden.

## Werkafspraken voor Claude
Deze regels gelden in elke sessie, op elke machine.

- **Nooit committen of pushen zonder toestemming.** Na een wijziging: melden wat er veranderd is,
  vragen "Zal ik committen en pushen?" en wachten op een uitdrukkelijk ja. Toestemming geldt alleen
  voor die ene wijziging, en apart voor commit en voor push; eerdere commits zijn geen doorlopende
  toestemming. Commit en push nooit in één shell-commando aan elkaar rijgen.
- **Stil werken, één keer rapporteren.** Geen stroom van bestandswijzigingen of tussentijds
  commentaar: wijzigingen met `Edit`/`Write`, één keer per bestand, geen bestandsinhoud in een
  Bash-commando plakken, niet teruglezen wat net geschreven is. Aan het eind één samenvatting van
  wat er veranderd is en wat de gebruiker moet controleren.
- **Eerst ontwerpen, dan bouwen.** Geen code in `brms/` voordat ARCHITECTURE.md het beschrijft én de
  gebruiker opdracht geeft om te bouwen. Onbesliste punten komen als [OPEN-n] in ARCHITECTURE.md §11;
  Claude beslist die nooit zelf en verzint niets buiten het ontwerp.
- **ARCHITECTURE.md bijhouden.** Opbouw per onderdeel: redenering → afgewezen alternatieven →
  specificatie. Elke wijziging krijgt een regel in de revisietabel (Versie / Datum / Auteur /
  Wijziging), auteur "Claude Code, <modelnaam>". De codeversie staat in `brms/__init__.py` (`VERSION`).
- **Ontwerpantwoorden kort en helder.** Begin met de keuze in één zin plus een aanbeveling. Noem
  uitvoeringsdetails alleen als ze de keuze veranderen; presenteer details niet als problemen.
  Korte vragenlijsten.
- **Ruim verklarend commentaar in de code, in het Nederlands.** Bij elk blok wat het doet en waarom,
  met verwijzing naar de paragraaf in ARCHITECTURE.md; elke ontwerpkeuze en elk shell-commando in
  deploy-scripts toegelicht. Liever iets te veel dan te weinig: de code moet maanden later nog te
  begrijpen zijn. Geldt voor Python, tests en shell.
- **Hoofdbranch is altijd `main`**, nooit `master`.
- **Taal:** Nederlands, in antwoorden, documenten en commentaar.
- **Sudo op de Pi** vraagt een wachtwoord: stappen met sudo voert de gebruiker zelf uit.
  `sudo rpi-clone` alleen op uitdrukkelijk verzoek.
- **`diversen/`** bevat eigen bestanden van de gebruiker (met geheimen) en blijft buiten git.
- **Niets herleidbaars in git.** De repo is openbaar. In documenten, commentaar, voorbeelden en
  tests staan geen gebruikersnamen, echte IP-adressen, Tailscale-namen, echte MAC-adressen,
  sleutels, wachtwoorden of de naam en ligplaats van de boot. Gebruik een omschrijving ("de
  beheerder van de Pi", "een vast adres") of een duidelijk voorbeeld (`192.168.1.50`,
  `A4:C1:38:00:00:01`, `boot@voorbeeld.nl`). De echte waarden staan alleen in `config/brms.toml`
  en in `diversen/`.

Claude Code-instellingen die met het project meekomen staan in `.claude/`: `settings.json`
(statusregel) en `statusline-command.sh` (branch | model | BRMS-versie | verbruik).

## Stand van de bouw (december 2026, code v0.31.1)
Gebouwd volgens ARCHITECTURE.md: de BLE-reader met de decoders voor BTHome v2, Ruuvi en Victron
(BMV, MPPT's, MultiPlus), de Shelly-reader (bilge en relais), MQTT (Mosquitto), de opslag in SQLite,
de alarmlaag met meldingen via Telegram en e-mail, de schakellaag (relais vanzelf of met de hand),
de camera-reader met live-beeld (go2rtc), de webinterface (overzicht, grafieken, opnames, alarmen,
systeem) en de beheeropdracht `brms` (monitor, simulatie, update).

Nog niet gebouwd: de back-up (open punt, zie hieronder), een listener van de broker op de
Tailscale-interface (§3.1) en een GPIO-reader. De open ontwerpvragen staan in ARCHITECTURE.md §11.
Elke volgende bouwstap pas na een uitdrukkelijke opdracht.

## Open punten
- Accu: nu 4× Victron AGM 12 V 110 Ah (440 Ah). Later deze winter vervangen door LiFePO4, 2× 300 Ah
  (600 Ah). Bij LiFePO4: niet laden onder 0 °C – BMS/lader regelt dit; geen eigen accutemperatuurmeting
  gepland. Bij de wissel de instellingen van de BMV (capaciteit, laadparameters) en de grens van het
  alarm "accu laag" opnieuw bekijken.
- Back-up: nog niet besloten waarheen (OneDrive of iets anders) en niet gebouwd; OPEN-16 in
  ARCHITECTURE.md §7.1 en §11.
- Data-abonnement voor de router: 40 GB per maand (afgesloten november 2026); het eSIM-profiel staat in de router en de mobiele verbinding werkt.
