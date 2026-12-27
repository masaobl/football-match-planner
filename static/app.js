const showMoreButton = document.getElementById("showMore");

let allMatches = [];
let showAll = false;
let selectionId = 0;

const competition = document.getElementById("competition");

const loadButton = document.getElementById("loadMatches");

const matchesDiv = document.getElementById("matches");

const statusDiv = document.getElementById("status");

const selectedMatchDiv = document.getElementById("selectedMatch");

loadButton.addEventListener("click", loadMatches);

showMoreButton.addEventListener("click", function () {
    showAll = !showAll;
    displayMatches();
});


async function loadMatches() {

    // Razveljavimo prejšnjo izbiro tekme
    selectionId++;

    // Počistimo podatke prejšnje tekme
    document.getElementById("selectedMatch").innerHTML = "";
    document.getElementById("weather").innerHTML = "";

    const competitionCode = competition.value;

    statusDiv.innerText = "Nalagam tekme ...";

    matchesDiv.innerHTML = "";
    selectedMatchDiv.innerText = "Tekma še ni izbrana.";

    showMoreButton.hidden = true;
    showAll = false;
    allMatches = [];

    try {

        const response = await fetch("/api/matches?competition=" + competitionCode);

        const data = await response.json();

        if (!data.success) {
            statusDiv.innerText = "Napaka: " + data.error;
            return;
        }

        if (data.matches.length === 0) {
            statusDiv.innerText = "Ni prihajajočih tekem.";
            return;
        }

        allMatches = data.matches;

        displayMatches();

    } catch (error) {

        statusDiv.innerText = "Napaka pri pridobivanju tekem.";
        console.error(error);
    }
}
function displayMatches() {

    matchesDiv.innerHTML = "";

    let matchesToShow;

    if (showAll) {
        matchesToShow = allMatches;
    } else {
        matchesToShow = allMatches.slice(0, 10);
    }

    statusDiv.innerText =
        "Prikazanih tekem: " +
        matchesToShow.length +
        " od " +
        allMatches.length;

    for (const match of matchesToShow) {

        const matchElement = document.createElement("div");

        const date = new Date(match.date);

        const title = document.createElement("strong");
        title.textContent = match.home_team + " - " + match.away_team;

        const dateElement = document.createElement("p");
        dateElement.textContent = date.toLocaleString("sl-SI");

        const button = document.createElement("button");
        button.innerText = "Izberi tekmo";

        button.addEventListener("click", function () {
            selectMatch(match);
        });

        matchElement.appendChild(title);
        matchElement.appendChild(dateElement);
        matchElement.appendChild(button);

        matchesDiv.appendChild(matchElement);
    }

    // Gumb prikažemo samo, če je več kot 10 tekem.
    showMoreButton.hidden = allMatches.length <= 10;

    if (showAll) {
        showMoreButton.innerText = "Prikaži manj";
    } else {
        showMoreButton.innerText = "Prikaži več";
    }
}

async function selectMatch(match) {
    selectionId++;
    const currentSelection = selectionId;

    document.getElementById("weather").innerHTML = "";
    selectedMatchDiv.innerHTML = `
        <p>
            Nalagam podatke o stadionu ...
        </p>
    `;


    try {

        const response = await fetch(
            "/api/stadium/"
            + match.home_team_id
        ); 

        const data = await response.json();

        // Preverimo, ali je uporabnik medtem izbral drugo tekmo
        if (currentSelection !== selectionId) {
            return;
        }

        if (!data.success) {
            console.error("Napaka:", data.error);
            selectedMatchDiv.innerHTML =
                "<p>Napaka: "
                + data.error
                + "</p>";

            return;
        }


        const date = new Date(match.date);


        selectedMatchDiv.innerHTML = `
            <h3>
                ${match.home_team}
                -
                ${match.away_team}
            </h3>

            <p>
                Datum:
                ${date.toLocaleString("sl-SI")}
            </p>

            <p>
                Stadion:
                ${data.stadium}
            </p>

            <p>
                Naslov:
                ${data.address}
            </p>

            <p>
                Latitude:
                ${data.latitude}
            </p>

            <p>
                Longitude:
                ${data.longitude}
            </p>
        `;
        await loadWeather(
            data.latitude,
            data.longitude,
            match.date,
            currentSelection
        );

    } catch (error) {
        if (currentSelection !== selectionId) {
            return;
        }

        selectedMatchDiv.innerHTML =
            "<p>Napaka pri pridobivanju stadiona.</p>";

        console.error("Napaka pri pridobivanju stadiona:",error);
    }
}
// Pridobivanje vremenske napovedi
async function loadWeather(latitude, longitude, date, currentSelection) {

    const weatherDiv = document.getElementById("weather");

    weatherDiv.textContent = "Pridobivam vremensko napoved...";

    try {

        // Pripravimo parametre za endpoint
        const params = new URLSearchParams({
            latitude: latitude,
            longitude: longitude,
            date: date
        });

        // Pošljemo zahtevo na Flask backend
        const response = await fetch("/api/weather?" + params);

        const data = await response.json();

        if (currentSelection !== selectionId) {
            return;
        }
        // Preverimo, ali je prišlo do napake
        if (!data.success) {
            weatherDiv.textContent = "Napaka: " + data.error;
            return;
        }

        // Preverimo, ali je napoved že na voljo
        if (!data.available) {
            weatherDiv.textContent = data.message;
            return;
        }

        // Pridobimo vremenske podatke
        const weather = data.weather;

        // Prikažemo vremensko napoved
        weatherDiv.innerHTML = `
            <h3>Vremenska napoved</h3>

            <p><strong>Temperatura:</strong>
                ${weather.temperature ?? "–"} °C
            </p>

            <p><strong>Verjetnost padavin:</strong>
                ${weather.precipitation_probability ?? "–"} %
            </p>

            <p><strong>Količina padavin:</strong>
                ${weather.precipitation ?? "–"} mm
            </p>

            <p><strong>Hitrost vetra:</strong>
                ${weather.wind_speed ?? "–"} km/h
            </p>
        `;

    } catch (error) {

        if (currentSelection !== selectionId) {
            return;
        }

        console.error("Napaka pri pridobivanju vremena:", error);

        weatherDiv.textContent =
            "Vremenske napovedi ni bilo mogoče pridobiti.";
    }
}