"use strict";

const form = document.querySelector(".filters");
const controls = form.querySelector("fieldset");
const count = document.querySelector("#result-count");
const empty = document.querySelector("#empty-results");
const reset = document.querySelector("#reset-filters");
const wildcards = form.elements.namedItem("wildcards");
const wildcardOption = form.querySelector('[name="type"] option[value="wildcard"]');
const copyStatus = document.querySelector("#copy-status");
const results = document.querySelector(".results");
const fields = ["q", "category", "type", "necessity"].filter((name) => form.elements.namedItem(name));
const formatNumber = new Intl.NumberFormat("fa-IR");

function normalized(text) {
    return text
        .normalize("NFKC")
        .toLowerCase()
        .replace(/[يى]/g, "ی")
        .replace(/ك/g, "ک")
        .replace(/[\u0640\u064B-\u065F\u0670]/g, "")
        .replace(/\u200c/g, " ")
        .replace(/[۰-۹٠-٩]/g, (digit) => String(digit.charCodeAt(0) & 15))
        .trim();
}

function labelFor(field, value) {
    const options = form.elements.namedItem(field)?.options;
    return Array.from(options ?? []).find((option) => option.value === value)?.text ?? "";
}

async function activateSearch() {
    const response = await fetch(document.body.dataset.dataset, { cache: "no-cache" });
    if (!response.ok) throw new Error("Dataset could not be loaded");
    const { entries } = await response.json();
    const scope = document.body.dataset.category;
    const rows = new Map(Array.from(results.querySelectorAll("[data-entry]"), (row) => [row.dataset.entry, row]));
    const index = entries.filter((entry) => !scope || entry.category === scope).map((entry) => ({
        entry,
        row: rows.get(entry.type + ":" + entry.value),
        text: normalized([
            entry.value, entry.name, entry.name_fa, entry.reason_fa,
            labelFor("category", entry.category),
            labelFor("type", entry.type),
            labelFor("necessity", entry.necessity),
        ].filter(Boolean).join(" ")),
    }));
    if (index.length !== rows.size || index.some(({ row }) => !row)) {
        throw new Error("The published dataset and catalog differ");
    }

    const filterUrl = new URL(location.href);
    wildcards.checked = filterUrl.searchParams.get("wildcards") !== "hide";
    for (const name of fields) {
        const field = form.elements.namedItem(name);
        const value = filterUrl.searchParams.get(name);
        if (value && (!field.options || Array.from(field.options).some((option) => option.value === value))) {
            field.value = value;
        }
    }

    function render(updateUrl = false) {
        const type = form.elements.namedItem("type");
        if (wildcardOption) wildcardOption.disabled = !wildcards.checked;
        if (!wildcards.checked && type.value === "wildcard") type.value = "";
        const values = Object.fromEntries(fields.map((name) => [name, form.elements.namedItem(name).value.trim()]));
        const terms = normalized(values.q).split(/\s+/).filter(Boolean);
        let shown = 0;
        for (const { entry, row, text } of index) {
            const matches = (!values.category || values.category === entry.category)
                && (!values.type || values.type === entry.type)
                && (wildcards.checked || entry.type !== "wildcard")
                && (!values.necessity || values.necessity === entry.necessity)
                && terms.every((term) => text.includes(term));
            row.hidden = !matches;
            if (matches) shown += 1;
        }
        count.textContent = formatNumber.format(shown) + " نتیجه";
        empty.hidden = shown !== 0;
        reset.hidden = wildcards.checked && !Object.values(values).some(Boolean);
        if (updateUrl) {
            for (const [name, value] of Object.entries(values)) {
                if (value) filterUrl.searchParams.set(name, value);
                else filterUrl.searchParams.delete(name);
            }
            if (wildcards.checked) filterUrl.searchParams.delete("wildcards");
            else filterUrl.searchParams.set("wildcards", "hide");
            filterUrl.hash = location.hash;
            if (filterUrl.href !== location.href) history.replaceState(null, "", filterUrl);
        }
    }

    let updateTimer;
    controls.disabled = false;
    wildcards.disabled = false;
    form.addEventListener("input", () => {
        window.clearTimeout(updateTimer);
        render();
        updateTimer = window.setTimeout(() => render(true), 250);
    });
    reset.addEventListener("click", () => {
        window.clearTimeout(updateTimer);
        form.reset();
        render(true);
        form.elements.namedItem("q").focus();
    });
    render(true);
}

if (navigator.clipboard) {
    for (const button of results.querySelectorAll("[data-copy]")) button.hidden = false;
    results.addEventListener("click", async (event) => {
        const button = event.target.closest("[data-copy]");
        if (!button) return;
        try {
            await navigator.clipboard.writeText(button.dataset.copy);
            button.textContent = "کپی شد";
            copyStatus.textContent = "قاعده کپی شد.";
        } catch {
            copyStatus.textContent = "کپی خودکار در این مرورگر در دسترس نیست.";
        }
    });
}

form.addEventListener("submit", (event) => event.preventDefault());
activateSearch().catch(() => {
    document.querySelector("#search-error").hidden = false;
});
