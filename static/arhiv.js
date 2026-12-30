// za arhiv.html
const competition = document.getElementById("competition");

const loadButton = document.getElementById("loadArchive");

const statusDiv = document.getElementById("status");

const roundTitle = document.getElementById("roundTitle");

const archiveTable = document.getElementById("archiveTable");

const archiveBody = document.getElementById("archiveBody");

const archiveFilters = document.getElementById("archiveFilters");

const teamFilter = document.getElementById("teamFilter");

const dateFilter = document.getElementById("dateFilter");

const filterButton = document.getElementById("filterButton");

const resetButton = document.getElementById("resetButton");

const exportXML = document.getElementById("exportXML");

const exportJSON = document.getElementById("exportJSON");

// Shranimo vse pridobljene tekme
let archiveMatches = [];
// tekme ki ustrezajo izbranim filtrom
let filteredMatches = [];

// Klik na gumb
loadButton.addEventListener("click", loadArchive);

filterButton.addEventListener("click", filterMatches);

resetButton.addEventListener("click", resetFilters);

exportXML.addEventListener("click", function () {
    exportMatches("xml");
});

exportJSON.addEventListener("click", function () {
    exportMatches("json");
});

// Pridobivanje tekem iz backenda
async function loadArchive() {

    const competitionCode = competition.value;
    // Odstranimo prejšnje opozorilo
    hideCacheWarning("archiveWarning");

    statusDiv.innerText = "Nalagam rezultate ...";

    roundTitle.innerText = "";

    archiveTable.hidden = true;

    archiveBody.innerHTML = "";

    archiveMatches = [];
    filteredMatches = [];

    archiveFilters.hidden = true;

    teamFilter.value = "";

    dateFilter.value = "";
// med pridobivanjem podatkov onemogočimo gumb da uporabnik ne pošlje več zahtev zaporedoma
    loadButton.disabled = true;

    try {

        const response = await fetch(
            "/api/archive?competition=" + competitionCode
        );

        const data = await response.json();

        if (!data.success) {

            statusDiv.innerText = "Napaka: " + data.error;

            return;
        }
        // Preverimo vir podatkov o arhivu
        showCacheWarning(
            "archiveWarning",
            data.source,
            data.updated_at,
            "Arhiva tekem trenutno ni mogoče osvežiti."
        );

        if (data.matches.length === 0) {

            statusDiv.innerText =
                "Ni zaključenih krogov.";

            return;
        }

        // Shranimo vse tekme
        archiveMatches = data.matches;
        filteredMatches = archiveMatches;

        fillTeamFilter();

        archiveFilters.hidden = false;

        // Prikažemo ime tekmovanja in številko kroga
        // [0] ker vse tekme v pridobljenem seznamu pripadajo istemu tekmovanju, lahko ime lige preberemo iz prve tekme
        roundTitle.innerText =
            archiveMatches[0].tekmovanje +
            " – " + data.round + ". krog";

        // Prikažemo tekme v tabeli
        displayArchive(filteredMatches);

    } catch (error) {

        statusDiv.innerText =
            "Napaka pri pridobivanju rezultatov.";

        console.error(error);

    } finally {
        
        loadButton.disabled = false;
    }
}


// Prikaz tekem v tabeli
function displayArchive(matches) {

    archiveBody.innerHTML = "";

    exportXML.disabled = matches.length === 0;
    exportJSON.disabled = matches.length === 0;

    if (matches.length === 0) {

        statusDiv.innerText =
            "Za izbrane filtre ni tekem.";

        archiveTable.hidden = true;

        return;
    }

    statusDiv.innerText =
        "Število tekem: " + matches.length;

    archiveTable.hidden = false;

    for (const match of matches) {

        const row = document.createElement("tr");

        // Datum
        const dateCell = document.createElement("td");

        const date = new Date(
            match.datum + "T00:00:00"
        );

        dateCell.textContent =
            date.toLocaleDateString("sl-SI");

        // Domača ekipa
        const homeCell = document.createElement("td");

        homeCell.textContent = match.domacaEkipa;

        // Rezultat
        const scoreCell = document.createElement("td");

        scoreCell.textContent =
            (match.goliDomaci ?? "-") +
            " : " +
            (match.goliGostje ?? "-");

        scoreCell.className = "score";

        // Gostujoča ekipa
        const awayCell = document.createElement("td");

        awayCell.textContent = match.gostujocaEkipa;

        // Dodajanje celic v vrstico
        row.appendChild(dateCell);
        row.appendChild(homeCell);
        row.appendChild(scoreCell);
        row.appendChild(awayCell);

        // Dodajanje vrstice v tabelo
        archiveBody.appendChild(row);
    }
}
// Napolnimo spustni seznam ekip
function fillTeamFilter() {

    teamFilter.innerHTML =
        '<option value="">Vse ekipe</option>';

    const teams = {};

    for (const match of archiveMatches) {

        teams[match.domacaEkipaId] = match.domacaEkipa;

        teams[match.gostujocaEkipaId] = match.gostujocaEkipa;
    }

    for (const id in teams) {

        const option = document.createElement("option");

        option.value = id;

        option.textContent = teams[id];

        teamFilter.appendChild(option);
    }
}

// Filtriranje po ekipi in datumu
function filterMatches() {

    const selectedTeam = teamFilter.value;

    const selectedDate = dateFilter.value;

    filteredMatches = archiveMatches;

    // Filtriranje po ekipi
    if (selectedTeam !== "") {

        filteredMatches = filteredMatches.filter(
            function (match) {

                return match.domacaEkipaId === selectedTeam ||
                       match.gostujocaEkipaId === selectedTeam;
            }
        );
    }

    // Filtriranje po datumu
    if (selectedDate !== "") {

        filteredMatches = filteredMatches.filter(
            function (match) {

                return match.datum === selectedDate;
            }
        );
    }

    displayArchive(filteredMatches);
}

// Ponastavitev filtrov
function resetFilters() {

    teamFilter.value = "";

    dateFilter.value = "";

    filteredMatches = archiveMatches;

    displayArchive(filteredMatches);
}
// Izvoz filtriranih tekem
async function exportMatches(format) {

    try {

        const response = await fetch(
            "/api/archive/export/" + format,
            {
                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(filteredMatches)
            }
        );

        if (!response.ok) {

            statusDiv.innerText =
                "Napaka pri izvozu podatkov.";

            return;
        }

        // Pridobimo vsebino datoteke
        // blob predstavlja podatke datoteke v pomnilniku brskalnika (xml ali json dokument)
        const blob = await response.blob();

        // Ustvarimo začasno povezavo do pripravljenih podatkov
        const url = URL.createObjectURL(blob);
        // ustvari HTML povezavo
        const link = document.createElement("a");

        link.href = url;

        // določi ime datoteke
        link.download = "tekme." + format;

        // Sprožimo prenos
        link.click();

        // Sprostimo začasno povezavo
        setTimeout(function () {
            URL.revokeObjectURL(url); // sprosti začasni URL, ko ga ne potrebujemo več
        }, 1000);

    } catch (error) {

        statusDiv.innerText =
            "Napaka pri prenosu datoteke.";

        console.error(error);
    }
}