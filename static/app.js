const showMoreButton = document.getElementById("showMore");

let allMatches = [];
let showAll = false;
let selectionId = 0;
// Podatki o trenutno načrtovanem obisku tekme
let visitPlan = null;
// Spremljanje pridobivanja vremenske napovedi;uspešno zaključena operacija brez uporabne vrednosti; počakamo na zakljucek pridobivanje vremena
let weatherRequest = Promise.resolve();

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

    // pocistimo podatke o visitplanu
    visitPlan = null;

    // Skrijemo prejšnja opozorila
    hideCacheWarning("matchesWarning");
    hideCacheWarning("teamWarning");
    hideCacheWarning("stadiumWarning");

    document.getElementById("routeSection").hidden = true;
    document.getElementById("routeResult").textContent = "";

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
        // Preverimo vir podatkov o tekmah
        showCacheWarning(
            "matchesWarning",
            data.source,
            data.updated_at,
            "Nogometnih tekem trenutno ni mogoče osvežiti."
        );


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
    //skrijemo vremensko napoved
    document.getElementById("weather").innerHTML = "";
    document.getElementById("weather").hidden = true;
    // Odstranimo podatke o prejšnji poti
    visitPlan = null;
    //skrijemo nacrtovanje poti
    document.getElementById("routeSection").hidden = true;
    document.getElementById("routeResult").textContent = "";

    document.getElementById("routeButton").disabled = false;
    document.getElementById("startLocation").disabled = false;

    // Odstranimo opozorila prejšnje tekme
    hideCacheWarning("teamWarning");
    hideCacheWarning("stadiumWarning");

    selectedMatchDiv.innerHTML = `
        <p>
            Nalagam podatke o tekmi ...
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
        // Opozorilo za podatke o domači ekipi
        showCacheWarning(
            "teamWarning",
            data.source,
            data.updated_at,
            "Podatkov o domači ekipi trenutno ni mogoče osvežiti."
        );

        // Opozorilo za koordinate stadiona
        showCacheWarning(
            "stadiumWarning",
            data.location_source,
            data.location_updated_at,
            "Lokacije stadiona trenutno ni mogoče osvežiti."
        );


        const date = new Date(match.date);

        let coordinatesHTML = "";

        if (data.coordinates_available) {
            coordinatesHTML = `
                <p><strong>Latitude:</strong> ${data.latitude}</p>
                <p><strong>Longitude:</strong> ${data.longitude}</p>
            `;
        }

        selectedMatchDiv.innerHTML = `
            <h3 id="matchTeams"></h3>

            <p>
                <strong>Datum:</strong>
                ${date.toLocaleString("sl-SI")}
            </p>

            <p>
                <strong>Stadion:</strong>
                <span id="stadiumName"></span>
            </p>

            <p>
                <strong>Naslov kluba:</strong>
                <span id="stadiumAddress"></span>
            </p>

            ${coordinatesHTML}
        `;

        document.getElementById("matchTeams").textContent =
            match.home_team + " - " + match.away_team;

        document.getElementById("stadiumName").textContent =
            data.stadium || "Ni podatka";

        document.getElementById("stadiumAddress").textContent =
            data.address || "Ni podatka";
        // Ustvarimo načrt obiska izbrane tekme
        visitPlan = {

            match: {
                id: match.id,
                home_team: match.home_team,
                away_team: match.away_team,
                date: match.date
            },

            stadium: {
                name: data.stadium,
                address: data.address,
                display_name: data.display_name,
                coordinates_available: data.coordinates_available,
                latitude: data.latitude,
                longitude: data.longitude
            },

            weather: null,

            route: null,

            recommendations: null
        };
        // Če koordinat stadiona ni bilo mogoče pridobiti
        if (!data.coordinates_available) {

            const warning = document.getElementById("stadiumWarning");

            warning.textContent =
                "⚠️ Koordinat stadiona ni bilo mogoče pridobiti.";

            warning.hidden = false;

            return;
        }
        // Prikažemo vremensko napoved
        document.getElementById("weather").hidden = false;
        // Prikažemo obrazec za načrtovanje poti
        document.getElementById("routeSection").hidden = false;
        // Pridobimo vremensko napoved
        weatherRequest = loadWeather(
            data.latitude,
            data.longitude,
            match.date,
            currentSelection
        );

        await weatherRequest;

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
        // Shranimo vremensko napoved v načrt obiska
        visitPlan.weather = weather;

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
// Izračun poti do izbranega stadiona
async function loadRoute() {

    const startInput = document.getElementById("startLocation");
    const routeResult = document.getElementById("routeResult");
    const routeButton = document.getElementById("routeButton");

    const startLocation = startInput.value.trim();

    // Preverimo vnos začetne lokacije
    if (!startLocation) {
        routeResult.textContent = "Vnesite začetno lokacijo.";
        return;
    }

    // Preverimo, ali je visitplan izbran
    if (!visitPlan) {
        routeResult.textContent = "Najprej izberite tekmo.";
        return;
    }
    if (!visitPlan.stadium.coordinates_available) {
        routeResult.textContent =
            "Izračun poti brez koordinat stadiona ni mogoč.";
        return;
    }

    // Zapomnimo si trenutno izbiro tekme
    const currentSelection = selectionId;
//odstranimo prejsnjo pot in priporocila
    visitPlan.route = null;
    visitPlan.recommendations = null;
    // Obvestilo uporabniku
    routeResult.textContent = "Izračunavam pot...";

    // Preprečimo večkratno pošiljanje zahtev
    routeButton.disabled = true;
    startInput.disabled = true;

    try {

        // Pripravimo parametre za endpoint
        const params = new URLSearchParams({
            start: startLocation,
            latitude: visitPlan.stadium.latitude,
            longitude: visitPlan.stadium.longitude
        });

        // Pošljemo zahtevo na Flask backend
        const response = await fetch("/api/route?" + params);

        const data = await response.json();

        // Preverimo, ali je uporabnik izbral drugo tekmo
        if (currentSelection !== selectionId) {
            return;
        }

        // Preverimo uspešnost zahteve
        if (!data.success) {
            routeResult.textContent = "Napaka: " + data.error;
            return;
        }
        // Shranimo podatke o poti v načrt obiska
        visitPlan.route = {
            start_location: data.start_location,
            distance_km: data.distance_km,
            duration_minutes: data.duration_minutes
        };

        // Pretvorimo minute v ure in minute
        const hours = Math.floor(data.duration_minutes / 60);
        const minutes = data.duration_minutes % 60;

        // Pripravimo zapis trajanja vožnje
        let duration;

        if (hours > 0) {
            duration = hours + " h " + minutes + " min";
        } else {
            duration = minutes + " min";
        }

        // Prikažemo rezultate
        // Prikažemo rezultate izračuna poti
        routeResult.innerHTML = `
            <h4>Podatki o poti</h4>

            <p>
                <strong>Začetna lokacija:</strong>
                <span id="routeStart"></span>
            </p>

            <p>
                <strong>Razdalja:</strong>
                ${data.distance_km} km
            </p>

            <p>
                <strong>Predviden čas vožnje:</strong>
                ${duration}
            </p>

            <button type="button" id="planButton">
                Pripravi načrt obiska
            </button>

            <div id="planResult" aria-live="polite"></div>
        `;

        document.getElementById("routeStart").textContent =
            data.start_location;
        // Ob kliku pripravimo načrt obiska
        document.getElementById("planButton").addEventListener(
            "click",
            loadVisitPlan
        );

    } catch (error) {

        if (currentSelection !== selectionId) {
            return;
        }

        console.error("Napaka pri izračunu poti:", error);

        routeResult.textContent =
            "Poti do stadiona ni bilo mogoče izračunati.";

    } finally {

        // Ponovno omogočimo gumb in vnosno polje
        if (currentSelection === selectionId) {
            routeButton.disabled = false;
            startInput.disabled = false;
        }
    }
}
// Oddaja obrazca za izračun poti
document.getElementById("routeForm").addEventListener(
    "submit",
    function(event) {

        event.preventDefault();

        loadRoute();
    }
);
// Ob spremembi začetne lokacije odstranimo pot in priporočila
document.getElementById("startLocation").addEventListener(
    "input",
    function() {

        if (visitPlan) {
            visitPlan.route = null;
            visitPlan.recommendations = null;
        }

        document.getElementById("routeResult").textContent = "";
    }
);

// Priprava načrta obiska preko poimenovane cevi
async function loadVisitPlan() {

    const button = document.getElementById("planButton");
    const result = document.getElementById("planResult");

    // Preverimo, ali je pot že izračunana
    if (!visitPlan || !visitPlan.route) {
        result.textContent = "Najprej izračunajte pot do stadiona.";
        return;
    }

    // Zapomnimo si trenutno izračunano pot
    const route = visitPlan.route;
    // Odstranimo prejšnja priporočila
    visitPlan.recommendations = null;

    // Omogoča prekinitev HTTP zahteve (asinhronih operacij, kot je HTTP zahteva fetch)
    const controller = new AbortController();

    let timeoutId;
    // Preprečimo večkratno pošiljanje zahtev
    button.disabled = true;

    result.textContent = "Pripravljam načrt obiska...";

    try {

        // Počakamo na zaključek pridobivanja vremena
        await weatherRequest;

        // Preverimo, ali je uporabnik medtem spremenil pot ali tekmo
        if (visitPlan?.route !== route) {
            return;
        }
        // Prekinemo zahtevo, če traja več kot 10 sekund
        timeoutId = setTimeout(function() {//po 10 sekundah izvede controller.abort()
            controller.abort();
        }, 10000);

        // Pošljemo podatke na Flask backend
        const response = await fetch("/api/visit-plan", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(visitPlan),

            signal: controller.signal
        });
        

        // Preberemo odgovor strežnika
        const data = await response.json();

        // Preverimo, ali je načrt še vedno aktualen
        if (visitPlan?.route !== route) {
            return;
        }

        // Preverimo uspešnost zahteve
        if (!response.ok || !data.success) {

            result.textContent =
                data.error || "Načrta ni bilo mogoče pripraviti.";

            return;
        }

        // Shranimo priporočila v načrt obiska
        visitPlan.recommendations = data.data;

        // ZAČASNO - preverjanje celotnega objekta
        //console.log("Celoten načrt obiska:", JSON.stringify(visitPlan, null, 2));
        // Prikažemo načrt obiska
        displayVisitPlan(visitPlan.recommendations, result);

    } catch (error) {

        // Preverimo, ali je uporabnik spremenil pot ali tekmo
        if (visitPlan?.route !== route) {
            return;
        }

        console.error("Napaka pri pripravi načrta:", error);

        // Preverimo, ali je bila zahteva prekinjena
        if (error.name === "AbortError") {//čaasovna prekoracitev

            result.textContent =
                "Priprava načrta obiska traja predolgo. Poskusite ponovno.";

        } else {

            result.textContent =
                "Načrta obiska ni bilo mogoče pripraviti. Poskusite ponovno.";
        }

    } finally {

        // Odstranimo časovno omejitev
        clearTimeout(timeoutId);

        // Ponovno omogočimo gumb
        button.disabled = false;
    }
}
// Prikaz priporočenega načrta obiska
function displayVisitPlan(plan, result) {

    // Pretvorimo prejete datume (pipe server vrne v ISO obliki: 2027-01-15T13:42:00+00:00)
    const departure = new Date(plan.recommended_departure);
    const arrival = new Date(plan.recommended_arrival);

    // Prikažemo osnovne podatke načrta
    result.innerHTML = `
        <h3>Priporočen načrt obiska</h3>

        <p>
            <strong>Priporočen odhod:</strong>
            ${departure.toLocaleString("sl-SI")}
        </p>

        <p>
            <strong>Priporočen prihod:</strong>
            ${arrival.toLocaleString("sl-SI")}
        </p>

        <p>
            <strong>Časovna rezerva:</strong>
            ${Number(plan.travel_buffer_minutes)} min
        </p>

        <p>
            <small>
                Časi so prikazani v časovnem pasu naprave.
            </small>
        </p>

        <h4>Opozorila in priporočila</h4>

        <ul></ul>
    `;

    // Pridobimo seznam za prikaz opozoril
    const warningsList = result.querySelector("ul");

    // Dodamo posamezna opozorila
    for (const warning of plan.warnings) {

        const item = document.createElement("li");

        item.textContent = warning;

        warningsList.appendChild(item);
    }
}