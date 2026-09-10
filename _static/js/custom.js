function updateTimeline(id, field) {

    const time = moment(field.value, "HH:mm");
    const elements = document.getElementsByClassName(id);
    const offset = moment.duration(0);
    let prevOffset = moment.duration(0);

    for (const el of elements) {
        const duration = moment.duration(el.getAttribute("duration"), "Z");
        if (duration.negative()) {
            offset.add(duration);
        }
    }

    for (const el of elements) {
        if (el.classList.contains("check")) {
            const diff = time.clone().add(prevOffset).diff(moment(el.innerText, "H:mm"));
            if (el.getAttribute("cmp") == ">" && diff < 0) {
                el.classList.add("check-danger")
                el.classList.remove("check-info")
            } else if (el.getAttribute("cmp") == "<" && diff > 0) {
                el.classList.add("check-danger")
                el.classList.remove("check-info")
            } else {
                el.classList.remove("check-danger")
                el.classList.add("check-info")
            }
        } else {
            const duration = moment.duration(el.getAttribute("duration"), "Z");
            el.innerText = `${time.clone().add(offset).format('HH:mm')} (${duration.clone().abs().format('+')})`;
            prevOffset = offset.clone();
            offset.add(duration.clone().abs());
        }
    }
}

function createTimeline(id) {
    const field = document.getElementById(id);
    updateTimeline(id, field);
    field.addEventListener("change", () => updateTimeline(id, field));
}

function pad(val) {
    return (val < 10) ? '0' + val : val;
}

Object.getPrototypeOf(moment.duration()).negative = function () { return this.asMilliseconds() < 0; };
Object.getPrototypeOf(moment.duration()).format = function (str) { return `${str == "+" ? (this.negative() ? "-" : "+") : ""}${Math.floor(this.clone().abs().asHours())}:${pad(this.clone().abs().minutes())}`; };


document.addEventListener("DOMContentLoaded", () => {
    const refreshButtons = document.querySelectorAll(".my-map-refresh-btn");
    refreshButtons.forEach(button => {
        button.addEventListener("click", function () {
            const container = this.closest(".my-map-container");
            const iframe = container.querySelector(".my-map-iframe");
            if (iframe) {
                iframe.src = iframe.src;
            }
        });
    });

    let theme = document.body.dataset.theme;
    const timelineHeaders = document.querySelectorAll(".timeline-header");
    for (const header of timelineHeaders) {
        createTimeline(header.id);
    }

    const timeEditors = document.querySelectorAll(".time-editor");
    const tps = [...timeEditors].map(header => {
        return new tempusDominus.TempusDominus(header, {
            display: {
                viewMode: 'clock',
                components: {
                    decades: false,
                    year: false,
                    month: false,
                    date: false,
                    hours: true,
                    minutes: true,
                    seconds: false
                },
                theme: theme
            },
            localization: {
                format: 'HH:mm'
            },
            stepping: 5
        });
    });

    const observer = new MutationObserver((mutationList) => {
        for (const mutation of mutationList) {
            if (mutation.type === 'attributes' && mutation.attributeName === 'data-theme') {
                theme = document.body.dataset.theme;
                console.log(`The theme just changed to: ${theme}`);
                for (const tp of tps) {
                    tp.updateOptions({
                        display: {
                            theme: theme
                        }
                    });
                }
            }
        }
    });

    observer.observe(document.body, {
        attributes: true,
        attributeFilter: ['data-theme']
    });
});