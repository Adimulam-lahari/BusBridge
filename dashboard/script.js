
const API_BASE = "";

const sourceInput = document.getElementById("source");
const destinationInput = document.getElementById("destination");
const travelDate = document.getElementById("travelDate");
const departureTime = document.getElementById("departureTime");
const maxTransfers = document.getElementById("maxTransfers");

const journeyForm = document.getElementById("journeyForm");
const searchButton = document.getElementById("searchButton");
const results = document.getElementById("results");
const statusMessage = document.getElementById("statusMessage");


// Set current local date and time

const now = new Date();

const pad = value => String(value).padStart(2, "0");

travelDate.value =
    `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;

departureTime.value =
    `${pad(now.getHours())}:${pad(now.getMinutes())}`;


// Prevent unsafe HTML rendering

function escapeHtml(value) {

    const element = document.createElement("div");

    element.textContent = String(value ?? "");

    return element.innerHTML;
}


// Display status messages

function showStatus(message, isError = false) {

    statusMessage.hidden = false;

    statusMessage.textContent = message;

    statusMessage.classList.toggle("error", isError);
}


function hideStatus() {

    statusMessage.hidden = true;
}


// Stop autocomplete

function setupAutocomplete(input, datalistId) {

    let timer;
    let controller;

    const datalist = document.getElementById(datalistId);

    input.addEventListener("input", () => {

        clearTimeout(timer);

        if (controller) {
            controller.abort();
        }

        datalist.replaceChildren();

        const search = input.value.trim();

        if (search.length < 2) {
            return;
        }

        timer = setTimeout(async () => {

            controller = new AbortController();

            try {

                const params = new URLSearchParams({
                    search: search,
                    limit: "20"
                });

                const response = await fetch(
                    `${API_BASE}/api/stops?${params}`,
                    { signal: controller.signal }
                );

                if (!response.ok) {
                    throw new Error("Stop search failed.");
                }

                const data = await response.json();

                if (input.value.trim() !== search) {
                    return;
                }

                const names = new Set(
                    data.stops.map(stop => stop.stop_name)
                );

                datalist.replaceChildren();

                names.forEach(name => {

                    const option = document.createElement("option");

                    option.value = name;

                    datalist.appendChild(option);
                });

            } catch (error) {

                if (error.name !== "AbortError") {
                    console.error(error);
                }
            }

        }, 300);
    });
}


setupAutocomplete(sourceInput, "sourceSuggestions");

setupAutocomplete(
    destinationInput,
    "destinationSuggestions"
);


// Swap source and destination

document.getElementById("swapButton")
    .addEventListener("click", () => {

        const previousSource = sourceInput.value;

        sourceInput.value = destinationInput.value;

        destinationInput.value = previousSource;
    });


// Convert GTFS seconds into readable time

function formatTime(seconds) {

    const hours = Math.floor(seconds / 3600);

    const minutes = Math.floor((seconds % 3600) / 60);

    const dayOffset = Math.floor(hours / 24);

    const time = `${pad(hours % 24)}:${pad(minutes)}`;

    return dayOffset > 0
        ? `${time} (+${dayOffset} day)`
        : time;
}


// Render journey results

function renderJourneys(data) {

    results.replaceChildren();

    if (!data.journeys || data.journeys.length === 0) {

        showStatus(
            "No journeys found. Try another time or increase maximum transfers."
        );

        return;
    }

    const heading = document.createElement("h2");

    heading.className = "results-heading";

    heading.textContent =
        `${data.journey_count} journey option(s) found`;

    results.appendChild(heading);

    data.journeys.forEach((journey, index) => {

        const card = document.createElement("article");

        card.className = "journey-card";

        const transferLabel = journey.transfers === 0
            ? "Direct bus"
            : `${journey.transfers} transfer(s)`;

        let legsHtml = "";

        journey.legs.forEach((leg, legIndex) => {

            if (legIndex > 0) {

                const waitMinutes =
                    (leg.transfer_waiting_seconds ?? 0) / 60;

                legsHtml += `
                    <div class="transfer-wait">
                        ⇄ Transfer at
                        ${escapeHtml(leg.boarding_stop)}
                        · Wait ${Math.round(waitMinutes)} min
                    </div>
                `;
            }

            legsHtml += `
                <div class="bus-leg">

                    <span class="bus-number">
                        🚌 ${escapeHtml(leg.bus_number)}
                    </span>

                    <div class="stop-line">
                        <span>
                            Board at
                            ${escapeHtml(leg.boarding_stop)}
                        </span>

                        <span class="stop-time">
                            ${formatTime(leg.departure_seconds)}
                        </span>
                    </div>

                    <p class="leg-detail">
                        ${escapeHtml(leg.intermediate_stops)}
                        intermediate stops
                    </p>

                    <div class="stop-line">
                        <span>
                            Get off at
                            ${escapeHtml(leg.destination_stop)}
                        </span>

                        <span class="stop-time">
                            ${formatTime(leg.arrival_seconds)}
                        </span>
                    </div>

                </div>
            `;
        });

        card.innerHTML = `

            <div class="journey-header">

                <div>
                    <small>
                        ${index === 0
                            ? "Earliest arrival"
                            : "Alternative journey"}
                    </small>

                    <div class="journey-duration">
                        ${Math.round(journey.total_journey_minutes)}
                        min
                    </div>
                </div>

                <span class="transfer-badge">
                    ${transferLabel}
                </span>

            </div>

            <div class="journey-summary">

                Arrival:
                <strong>
                    ${formatTime(journey.arrival_seconds)}
                </strong>

                <br>

                Initial wait:
                ${Math.round(journey.initial_waiting_minutes)} min

                · Bus travel:
                ${Math.round(journey.bus_travel_minutes)} min

                · Transfer wait:
                ${Math.round(journey.transfer_waiting_minutes)} min

            </div>

            ${legsHtml}
        `;

        results.appendChild(card);
    });
}


// Journey search

journeyForm.addEventListener("submit", async event => {

    event.preventDefault();

    const source = sourceInput.value.trim();

    const destination = destinationInput.value.trim();

    results.replaceChildren();

    if (source.toLowerCase() === destination.toLowerCase()) {

        showStatus(
            "Source and destination must be different.",
            true
        );

        return;
    }

    searchButton.disabled = true;

    searchButton.textContent = "Finding your journey...";

    showStatus(
        "Searching available buses. The first search for a date may take longer while the transit network loads."
    );

    try {

        const params = new URLSearchParams({

            source: source,

            destination: destination,

            travel_date: travelDate.value,

            departure_time: departureTime.value,

            max_transfers: maxTransfers.value
        });

        const response = await fetch(
            `${API_BASE}/api/journeys?${params}`
        );

        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Unable to find journeys."
            );
        }

        hideStatus();

        renderJourneys(data);

    } catch (error) {

        showStatus(error.message, true);

    } finally {

        searchButton.disabled = false;

        searchButton.textContent = "Find my journey →";
    }
});
