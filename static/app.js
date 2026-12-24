const competition = document.getElementById("competition");

const loadButton = document.getElementById("loadMatches");

const matchesDiv = document.getElementById("matches");

const statusDiv = document.getElementById("status");


loadButton.addEventListener("click", loadMatches);


async function loadMatches() {

    const competitionCode = competition.value;

    statusDiv.innerText ="Nalagam tekme ...";

    matchesDiv.innerHTML = "";


    try {

        const response = await fetch("/api/matches?competition="+ competitionCode);

        const data = await response.json();


        if (!data.success) {
            statusDiv.innerText = "Napaka: " + data.error;
            return;
        }


        if (data.matches.length === 0) {
            statusDiv.innerText ="Ni prihajajočih tekem.";
            return;
        }


        statusDiv.innerText ="Najdene tekme: "+ data.matches.length;


        for (const match of data.matches) {

            const matchElement = document.createElement("div");

            const date =new Date(match.date);

            matchElement.innerHTML = `
                <p>
                    <strong>
                        ${match.home_team}
                        -
                        ${match.away_team}
                    </strong>
                    <br>
                    ${date.toLocaleString("sl-SI")}
                </p>
            `;

            matchesDiv.appendChild(
                matchElement
            );
        }

    } catch (error) {

        statusDiv.innerText =
            "Napaka pri pridobivanju tekem.";

        console.error(error);
    }
}