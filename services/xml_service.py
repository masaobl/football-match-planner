import xml.etree.ElementTree as ET
# standardna knjižnica za delo s xml dokumenti (branje, ustvarjanje, spreminjanje, zapisovanje)

# ustvari 3 xml dokumente
def ustvari_xml_podatke(matches): # matches - seznam slovarjev s podatki o nogometnih tekmah

    # Ustvarimo 3 korenske elemente
    tekmovanja = ET.Element("tekmovanja")
    ekipe = ET.Element("ekipe")
    tekme = ET.Element("tekme")

    # Preprečimo podvajanje ekip in tekmovanj;set za unikatne vrednosti
    dodane_ekipe = set()
    dodana_tekmovanja = set()

    for match in matches:

        tekmovanje_id = str(match["competition_id"])

        # Ustvarjanje XML podatkov o tekmovanjih; ker ne želimo 10-krat zapisati istega tekmovanja v XML
        if tekmovanje_id not in dodana_tekmovanja:
                # dodajanje xml podelementa
            tekmovanje = ET.SubElement(
                tekmovanja,
                "tekmovanje",
                id=tekmovanje_id
            )

            ET.SubElement(
                tekmovanje, "ime"
            ).text = match["competition"]
            # zapomnimo si njegov id
            dodana_tekmovanja.add(tekmovanje_id)

        # Podatki domače in gostujoče ekipe
        # seznam ki vsebuje 2 tupla - lahko domačo in gostujočo ekipo obdelamo z isto programsko kodo
        podatki_ekip = [
            (match["home_team_id"], match["home_team"]),
            (match["away_team_id"], match["away_team"])
        ]
# zanka skozi obe ekipi
        for ekipa_id, ime_ekipe in podatki_ekip:

            ekipa_id = str(ekipa_id)
            # podobno kot za tekmovanja, iščemo unikaten id da ne ponavljamo
            if ekipa_id not in dodane_ekipe:
                #ustvari podelement XML z atriubtom id
                ekipa = ET.SubElement(
                    ekipe,
                    "ekipa",
                    id=ekipa_id
                )
                # doda še ime ekipe
                ET.SubElement(
                    ekipa, "ime"
                ).text = ime_ekipe

                dodane_ekipe.add(ekipa_id)

        # Ustvarjanje XML podatkov o tekmah
        tekma = ET.SubElement(
            tekme,
            "tekma",
            id=str(match["id"]),
            tekmovanjeId=tekmovanje_id
        )

        ET.SubElement(tekma, "datum").text = match["date"][:10]

        ET.SubElement(tekma, "casUTC").text = match["date"][11:19]

        ET.SubElement(tekma, "status").text = match["status"]

        ET.SubElement(tekma, "krog").text = str(match["matchday"])

        ET.SubElement(tekma, "domacaEkipaId").text = str(
            match["home_team_id"]
        )

        ET.SubElement(tekma, "gostujocaEkipaId").text = str(
            match["away_team_id"]
        )

        if match["home_goals"] is not None:
            ET.SubElement(tekma, "goliDomaci").text = str(
                match["home_goals"]
            )

        if match["away_goals"] is not None:
            ET.SubElement(tekma, "goliGostje").text = str(
                match["away_goals"]
            )

    # Serializacija XML dokumentov (pretvorba xml drevesa v besedilno obliko XML, v pythonov niz; foo vrne slovavr s 3 xml dokumenti v besedilni obliki)
    return {
        "tekmovanja": ET.tostring(tekmovanja, encoding="unicode"),
        "ekipe": ET.tostring(ekipe, encoding="unicode"),
        "tekme": ET.tostring(tekme, encoding="unicode")
    }

#deserializacija tekmovanj; prebiranje xml podatke o tekmovanih
def preberi_tekmovanja(xml_podatki):
#branje xml iz besedilnega niza
    koren = ET.fromstring(xml_podatki)

    tekmovanja = {}

    for element in koren.findall("tekmovanje"):
        # branje atributa
        id_tekmovanja = element.get("id")

        tekmovanja[id_tekmovanja] = {
            "id": id_tekmovanja,
            "ime": element.findtext("ime") #branje vsebine elementa
        }

    return tekmovanja
#deserializacija ekip
def preberi_ekipe(xml_podatki):

    koren = ET.fromstring(xml_podatki)

    ekipe = {}

    for element in koren.findall("ekipa"):

        id_ekipe = element.get("id")

        ekipe[id_ekipe] = {
            "id": id_ekipe,
            "ime": element.findtext("ime")
        }

    return ekipe
#deserializacija tekem
def preberi_tekme(xml_podatki):

    koren = ET.fromstring(xml_podatki)

    tekme = {}

    for element in koren.findall("tekma"):

        id_tekme = element.get("id")

        tekme[id_tekme] = {
            "id": id_tekme,
            "tekmovanjeId": element.get("tekmovanjeId"),
            "datum": element.findtext("datum"),
            "casUTC": element.findtext("casUTC"),
            "status": element.findtext("status"),
            "krog": element.findtext("krog"),
            "domacaEkipaId": element.findtext("domacaEkipaId"),
            "gostujocaEkipaId": element.findtext("gostujocaEkipaId"),
            "goliDomaci": element.findtext("goliDomaci"),
            "goliGostje": element.findtext("goliGostje")
        }

    return tekme
#povezovanje prek ID-jev; sprejme 3 slovarje ki smo jih pridobili s deserializacijo
def povezi_podatke(tekme, ekipe, tekmovanja):

    povezane_tekme = []

    for tekma in tekme.values():# values vrne vrednosti slovarja brez njegovih ključev

        domaca_id = tekma["domacaEkipaId"]
        gostujoca_id = tekma["gostujocaEkipaId"]
        tekmovanje_id = tekma["tekmovanjeId"]

        # Poiščemo ustrezne podatke prek ID-jev
        domaca = ekipe[domaca_id]
        gostujoca = ekipe[gostujoca_id]
        tekmovanje = tekmovanja[tekmovanje_id]

        povezana_tekma = {
            "id": tekma["id"],
            "datum": tekma["datum"],
            "casUTC": tekma["casUTC"],
            "status": tekma["status"],
            "krog": tekma["krog"],

            "tekmovanje": tekmovanje["ime"],
            "tekmovanjeId": tekmovanje_id,

            "domacaEkipa": domaca["ime"],
            "domacaEkipaId": domaca_id,

            "gostujocaEkipa": gostujoca["ime"],
            "gostujocaEkipaId": gostujoca_id,

            "goliDomaci": tekma["goliDomaci"],
            "goliGostje": tekma["goliGostje"]
        }

        povezane_tekme.append(povezana_tekma)

    return povezane_tekme

# združevanje vseh korakov
def pripravi_arhiv(matches):

    # Serializacija
    xml_podatki = ustvari_xml_podatke(matches)

    # Deserializacija
    tekmovanja = preberi_tekmovanja(
        xml_podatki["tekmovanja"]
    )

    ekipe = preberi_ekipe(
        xml_podatki["ekipe"]
    )

    tekme = preberi_tekme(
        xml_podatki["tekme"]
    )

    # Povezovanje podatkov
    povezane_tekme = povezi_podatke(
        tekme,
        ekipe,
        tekmovanja
    )

    return povezane_tekme

def izvozi_xml(filtrirane_tekme):

    koren = ET.Element("tekme")
    # za vsako filtrirano tekmo ustvarimo podelement tekma in nastavim atribut id
    for tekma in filtrirane_tekme:

        element_tekme = ET.SubElement(
            koren,
            "tekma",
            id=str(tekma["id"])
        )
# items omogoča da se sprehodimo skozi vse pare kljjuc vrednost v slovarju
        for kljuc, vrednost in tekma.items():

            if kljuc == "id":
                continue
# ime xml podelementa je enako trenutnemu kljucu slovarja
            podatek = ET.SubElement(
                element_tekme,
                kljuc
            )

            if vrednost is not None:
                podatek.text = str(vrednost)
# element tree objekt ki predstavlja celotno xml drevo
    drevo = ET.ElementTree(koren)
# indent poskrbi za zamike in nove vrstice v xml dokumentu da je ta bolj berljiv
    ET.indent(drevo, space="    ")

    return ET.tostring(
        koren,
        encoding="utf-8",
        xml_declaration=True
    )