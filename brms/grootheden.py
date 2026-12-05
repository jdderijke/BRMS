"""Tabel van grootheden (ARCHITECTURE.md §5.3.3).

Eén plek in de code; ARCHITECTURE.md bevat een kopie. Een reader kan alleen grootheden
uit deze tabel publiceren. De soort ligt hier vast (niet in de configuratie), zodat een
configfout een toestand nooit tot gemiddelde kan maken (§5.3.2).
"""

from dataclasses import dataclass

DOORLOPEND = "doorlopend"  # opslag: gemiddelde per interval
TOESTAND = "toestand"      # 0/1 of een code; opslag: bij elke verandering + actuele toestand per interval
TOENAME = "toename"        # opslag: som per interval

SOORTEN = (DOORLOPEND, TOESTAND, TOENAME)


@dataclass(frozen=True)
class Grootheid:
    naam: str
    eenheid: str
    soort: str
    # Het aantal decimalen waarmee het web een waarde van deze grootheid toont (§5.3.3,
    # v0.61). Alleen voor het tonen: de opslag en de alarmen rekenen met de volle waarde.
    # Een vast aantal per grootheid houdt de getallen op het scherm even breed, zodat de
    # tekst niet verspringt als een waarde verandert.
    decimalen: int


# De decimalen (§5.3.3): 0 voor luchtdruk, toestanden (0/1), versnelling, rssi, beweging en
# resterende tijd; 1 voor temperatuur, vocht, laadtoestand, (zonne)vermogen en verbruik;
# 2 voor spanningen en stromen. Slagzij 0 (hele graden, v0.88); de alarmlaag gebruikt
# dit aantal ook voor de slagzij in een melding (v0.89, alarms.waardetekst).
GROOTHEDEN: dict[str, Grootheid] = {
    g.naam: g
    for g in (
        Grootheid("temperatuur", "°C", DOORLOPEND, 1),
        Grootheid("vocht", "%", DOORLOPEND, 1),
        Grootheid("luchtdruk", "hPa", DOORLOPEND, 0),
        Grootheid("versnelling_x", "mG", DOORLOPEND, 0),
        Grootheid("versnelling_y", "mG", DOORLOPEND, 0),
        Grootheid("versnelling_z", "mG", DOORLOPEND, 0),
        # Afgeleid uit de versnellingen (§5.2.5, brms/afleiden.py). Het getal heeft een
        # teken: positief = stuurboord, negatief = bakboord. Zie `zijde` hieronder.
        # Hele graden (v0.88): de hoek is op 1 à 2 graden nauwkeurig (§5.2.5), een decimaal
        # suggereert meer dan de sensor kan.
        Grootheid("slagzij", "graden", DOORLOPEND, 0),
        Grootheid("beweging", "aantal", TOENAME, 0),
        Grootheid("batterijspanning", "V", DOORLOPEND, 2),
        Grootheid("rssi", "dBm", DOORLOPEND, 0),
        Grootheid("spanning", "V", DOORLOPEND, 2),
        Grootheid("stroom", "A", DOORLOPEND, 2),
        Grootheid("soc", "%", DOORLOPEND, 1),
        Grootheid("verbruikt", "Ah", DOORLOPEND, 1),
        Grootheid("resterende_tijd", "min", DOORLOPEND, 0),
        Grootheid("zonnevermogen", "W", DOORLOPEND, 1),
        Grootheid("laadstroom_zon", "A", DOORLOPEND, 2),
        Grootheid("walstroom", "0/1", TOESTAND, 0),
        Grootheid("bilge", "0/1", TOESTAND, 0),
        Grootheid("bilgepomp", "0/1", TOESTAND, 0),
        # Het Shelly-relais (§5.2.6): de stand van het relais, en wat het geschakelde
        # apparaat (de kachel) opneemt. Spanning en stroom van de plug gebruiken de
        # bestaande grootheden 'spanning' en 'stroom'.
        Grootheid("relais", "0/1", TOESTAND, 0),
        Grootheid("vermogen", "W", DOORLOPEND, 1),
        # De MultiPlus met VE.Bus Smart dongle (§5.2.2 punt 4, besluit OPEN-47 en OPEN-50).
        # Eigen namen, en niet 'vermogen' en 'temperatuur': een alarmregel op
        # 'temperatuur' (vorst) neemt zo niet ongemerkt de accu mee, en 'vermogen' kan
        # maar voor één van de twee vermogens. 0 decimalen: de dongle zendt hele getallen.
        Grootheid("vermogen_ac_in", "W", DOORLOPEND, 0),
        Grootheid("vermogen_ac_uit", "W", DOORLOPEND, 0),
        Grootheid("accutemperatuur", "°C", DOORLOPEND, 0),
        # De apparaattoestand is een code (besluit OPEN-51): het getal van Victron wordt
        # opgeslagen, het web en de meldingen tonen de tekst uit TEKSTEN hieronder. De
        # soort is toestand: een code wordt nooit gemiddeld (het gemiddelde van bulk en
        # float is geen bestaande toestand). Het is de eerste toestand met meer waarden
        # dan 0 en 1.
        Grootheid("apparaattoestand", "code", TOESTAND, 0),
    )
}

# Grootheden waarvan de waarde een code is die als tekst getoond wordt (§5.2.2 punt 4,
# besluit OPEN-51): naam -> {code: tekst}. Op de bus, in de database en in een alarmregel
# in brms.toml staat het getal; de webpagina's krijgen deze tabel mee (brms/web) en de
# alarmlaag gebruikt hem voor de tekst in een melding (alarms.waardetekst).
# De codes zijn die van de bibliotheek victron-ble (OperationMode, versie 0.9.3).
TEKSTEN: dict[str, dict[int, str]] = {
    "apparaattoestand": {
        0: "uit",
        1: "laag vermogen",
        2: "fout",
        3: "bulk",
        4: "absorptie",
        5: "float",
        6: "opslag (storage)",
        7: "egaliseren",
        9: "omvormen",
        11: "voeding",
        245: "opstarten",
        246: "herhaalde absorptie",
        247: "herstellen",
        248: "accu veilig",
        249: "actief",
        252: "externe besturing",
    },
}


def tekst(naam: str, waarde: float) -> str | None:
    """De tekst bij een code, of None als de grootheid gewoon als getal getoond wordt.
    Een code die niet in de tabel staat, wordt het getal zelf.

    Voorbeeld: tekst("apparaattoestand", 3.0) -> "bulk";  tekst("apparaattoestand", 8.0)
    -> "8";  tekst("temperatuur", 3.0) -> None.
    """
    if naam not in TEKSTEN:
        return None
    return TEKSTEN[naam].get(round(waarde), f"{waarde:g}")


def soort(naam: str) -> str:
    """Soort van een grootheid; KeyError bij een onbekende grootheid."""
    return GROOTHEDEN[naam].soort


# --- Bedienbare grootheden (§5.4.2 punt 8) ------------------------------------------------
# Een grootheid is bij een sensortype alleen te lezen, of te lezen én te bedienen. Welke
# grootheden bedienbaar zijn, legt de decoder van het type vast (bijv.
# readers/shelly_relais.BEDIENBAAR), samen met de vorm van de bediening:
#
#   AANUIT   twee standen; in het web een schuifknop (het relais van de kachel);
#   WAARDE   een in te voeren getal tussen een kleinste en een grootste waarde, met een
#            stap; in het web een invoerveldje (bijv. de instelling van een thermostaat).
#            Zo'n sensortype is er nog niet; het web is erop voorbereid (§5.6).
#
# Of een bedienbare grootheid bij een bepaalde sensor ook echt bediend mag worden, staat in
# brms.toml: het veld `controls` van die sensor (zie config.bedienbaar).
AANUIT = "aan/uit"
WAARDE = "waarde"


@dataclass(frozen=True)
class Bediening:
    """Hoe een bedienbare grootheid bediend wordt (§5.4.2 punt 8)."""
    vorm: str                       # AANUIT of WAARDE
    # Alleen bij WAARDE: de grenzen waarbinnen een ingevoerde waarde moet liggen, en de
    # stap waarmee het invoerveldje op- en aftelt.
    laagste: float | None = None
    hoogste: float | None = None
    stap: float | None = None


# Grootheden die getoond worden met een kant in plaats van een teken (§5.2.5 punt 10):
# naam -> (kant bij een positieve waarde, kant bij een negatieve waarde). De gebruiker
# rekent met stuurboord en bakboord, niet met plus en min; het teken staat alleen in
# brms.toml en in de database. De webpagina krijgt deze tabel mee (brms/web).
ZIJDEN: dict[str, tuple[str, str]] = {"slagzij": ("sb", "bb")}


def zijde(naam: str, waarde: float) -> str | None:
    """De kant waarmee een waarde getoond wordt ('sb' of 'bb'), of None als de grootheid
    gewoon met haar eenheid getoond wordt. Bij precies 0 is er geen kant: dan "" (leeg).

    Voorbeeld: zijde("slagzij", -1.8) -> "bb";  zijde("temperatuur", -1.8) -> None.
    """
    if naam not in ZIJDEN:
        return None
    positief, negatief = ZIJDEN[naam]
    return positief if waarde > 0 else negatief if waarde < 0 else ""
