"use strict";

const MINUTES_PER_DAY = 24 * 60;

function parseClock(value) {
    const match = /^(\d{1,2}):(\d{2})$/.exec(value.trim());
    if (!match) return null;

    const hours = Number(match[1]);
    const minutes = Number(match[2]);
    if (hours > 23 || minutes > 59) return null;
    return hours * 60 + minutes;
}

function parseDuration(value) {
    const match = /^(-?)(\d+):(\d{2})$/.exec(value.trim());
    if (!match) return null;

    const minutes = Number(match[3]);
    if (minutes > 59) return null;
    const duration = Number(match[2]) * 60 + minutes;
    return match[1] === "-" ? -duration : duration;
}

function formatClock(totalMinutes) {
    const normalized = ((totalMinutes % MINUTES_PER_DAY) + MINUTES_PER_DAY) % MINUTES_PER_DAY;
    const hours = Math.floor(normalized / 60);
    const minutes = normalized % 60;
    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
}

function formatDuration(totalMinutes) {
    const duration = Math.abs(totalMinutes);
    return `+${Math.floor(duration / 60)}:${String(duration % 60).padStart(2, "0")}`;
}

function updateTimeline(timelineId, field) {
    const start = parseClock(field.value);
    if (start === null) {
        field.setAttribute("aria-invalid", "true");
        return;
    }
    field.removeAttribute("aria-invalid");

    const elements = [...document.getElementsByClassName(timelineId)];
    let offset = elements.reduce((total, element) => {
        const duration = parseDuration(element.dataset.duration ?? "");
        return duration !== null && duration < 0 ? total + duration : total;
    }, 0);
    let previousOffset = 0;

    for (const element of elements) {
        if (element.classList.contains("check")) {
            const limit = parseClock(element.textContent ?? "");
            if (limit === null) continue;

            const difference = start + previousOffset - limit;
            const comparator = element.dataset.comparator;
            const invalid = (comparator === ">" && difference < 0)
                || (comparator === "<" && difference > 0);
            element.classList.toggle("check-danger", invalid);
            element.classList.toggle("check-info", !invalid);
            continue;
        }

        const duration = parseDuration(element.dataset.duration ?? "");
        if (duration === null) continue;

        element.textContent = `${formatClock(start + offset)} (${formatDuration(duration)})`;
        previousOffset = offset;
        offset += Math.abs(duration);
    }
}

function createTimeline(field) {
    if (!field.id) return;
    updateTimeline(field.id, field);
    field.addEventListener("change", () => updateTimeline(field.id, field));
}

function initializeMaps() {
    for (const button of document.querySelectorAll(".my-map-refresh-btn")) {
        button.addEventListener("click", () => {
            const iframe = button.closest(".my-map-container")?.querySelector(".my-map-iframe");
            if (iframe instanceof HTMLIFrameElement) iframe.src = iframe.src;
        });
    }
}

function initializeTimePickers(fields) {
    if (typeof tempusDominus === "undefined") return [];

    const theme = document.body.dataset.theme;
    return fields.map((field) => new tempusDominus.TempusDominus(field, {
        display: {
            viewMode: "clock",
            components: {
                decades: false,
                year: false,
                month: false,
                date: false,
                hours: true,
                minutes: true,
                seconds: false
            },
            theme
        },
        localization: { format: "HH:mm" },
        stepping: 5
    }));
}

document.addEventListener("DOMContentLoaded", () => {
    initializeMaps();

    const fields = [...document.querySelectorAll(".timeline-header")]
        .filter((field) => field instanceof HTMLInputElement);
    fields.forEach(createTimeline);

    const timePickers = initializeTimePickers(fields);
    if (timePickers.length === 0) return;

    const observer = new MutationObserver(() => {
        const theme = document.body.dataset.theme;
        for (const picker of timePickers) picker.updateOptions({ display: { theme } });
    });
    observer.observe(document.body, {
        attributes: true,
        attributeFilter: ["data-theme"]
    });
});
