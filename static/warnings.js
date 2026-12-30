// Prikaz opozorila ob uporabi starejših podatkov
function showCacheWarning(elementId, source, updatedAt, message) {

    const warning = document.getElementById(elementId);

    // Če podatki niso zastareli, skrijemo opozorilo
    if (source !== "stale") {
        warning.hidden = true;
        warning.textContent = "";
        return;
    }

    // Pretvorba Unix časovnega žiga v datum
    const date = new Date(updatedAt * 1000); //python vrne čas v sekundah, date pričakuje milisekunde zato krat 1000

    // Oblikovanje datuma v slovenskem zapisu
    const formattedDate = date.toLocaleString("sl-SI");

    // Prikaz opozorila
    warning.textContent =
        "⚠️ " + message +
        " Prikazani so zadnji uspešno pridobljeni podatki." +
        " Zadnja posodobitev: " + formattedDate + ".";

    warning.hidden = false;
}


// Skrivanje opozorila
function hideCacheWarning(elementId) {

    const warning = document.getElementById(elementId);

    warning.hidden = true;
    warning.textContent = "";
}