"use strict";

const form = document.querySelector(".filters");
const controls = form.querySelector("fieldset");
const count = document.querySelector("#result-count");
const empty = document.querySelector("#empty-results");
const reset = document.querySelector("#reset-filters");
const emptyReset = document.querySelector("#empty-reset");
const wildcards = form.elements.namedItem("wildcards");
const wildcardOption = form.querySelector('[name="type"] option[value="wildcard"]');
const copyStatus = document.querySelector("#copy-status");
const results = document.querySelector(".results");
const resultHead = results.querySelector(".result-head");
const downloads = document.querySelector(".downloads");
const catalog = document.querySelector("#catalog");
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

function parseAddress(value) {
    if (!value.includes(":")) {
        if (!/^(?:0|[1-9][0-9]{0,2})(?:\.(?:0|[1-9][0-9]{0,2})){3}$/.test(value)) return null;
        const octets = value.split(".").map(Number);
        if (octets.some((octet) => octet > 255)) return null;
        return { bits: 32, number: octets.reduce((number, octet) => (number << 8n) + BigInt(octet), 0n) };
    }

    if (!/^[0-9a-f:.]+$/.test(value)) return null;
    let hostname;
    try {
        hostname = new URL("http://[" + value + "]/").hostname.slice(1, -1);
    } catch {
        return null;
    }

    const [head, tail] = hostname.split("::");
    const left = head ? head.split(":") : [];
    const right = tail ? tail.split(":") : [];
    const parts = tail === undefined ? left : [...left, ...Array(8 - left.length - right.length).fill("0"), ...right];
    return { bits: 128, number: parts.reduce((number, part) => (number << 16n) + BigInt("0x" + part), 0n) };
}

function indexedRange(entry) {
    if (entry.type === "domain" || entry.type === "wildcard") return null;
    const [value, prefix] = entry.value.split("/");
    const address = parseAddress(value);
    const shift = BigInt(address.bits - Number(prefix ?? address.bits));
    return { bits: address.bits, shift, network: address.number >> shift };
}

function hostnameTerm(text) {
    const hostname = text.replace(/\.$/, "");
    return /^[a-z0-9-]+(?:\.[a-z0-9-]+)+$/.test(hostname) ? hostname : null;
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
        range: indexedRange(entry),
        suffix: entry.type === "wildcard" ? entry.value.slice(1) : null,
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
        const terms = normalized(values.q).split(/\s+/).filter(Boolean)
            .map((text) => ({ text, address: parseAddress(text), hostname: hostnameTerm(text) }));
        let shown = 0;
        for (const { entry, row, text, range, suffix } of index) {
            const matches = (!values.category || values.category === entry.category)
                && (!values.type || values.type === entry.type)
                && (wildcards.checked || entry.type !== "wildcard")
                && (!values.necessity || values.necessity === entry.necessity)
                && terms.every((term) => term.address
                    ? range?.bits === term.address.bits && (term.address.number >> range.shift) === range.network
                    : text.includes(term.text) || Boolean(suffix && term.hostname?.endsWith(suffix)));
            row.hidden = !matches;
            if (matches) shown += 1;
        }
        const shownCount = formatNumber.format(shown);
        const totalCount = formatNumber.format(index.length);
        const label = shown === index.length ? shownCount + " مقصد" : shownCount + " از " + totalCount + " مقصد";
        if (count.textContent !== label) count.textContent = label;
        resultHead.hidden = shown === 0;
        empty.hidden = shown !== 0;
        const hasFilters = !wildcards.checked || Object.values(values).some(Boolean);
        reset.hidden = !hasFilters || shown === 0;
        emptyReset.hidden = !hasFilters;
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
    function clearFilters() {
        window.clearTimeout(updateTimer);
        form.reset();
        render(true);
        form.elements.namedItem("q").focus();
    }
    reset.addEventListener("click", clearFilters);
    emptyReset.addEventListener("click", clearFilters);
    render(true);
}

if (navigator.clipboard?.writeText) {
    results.setAttribute("data-copy-ready", "");
    const copySelector = "[data-copy], [data-copy-link]";
    for (const button of catalog.querySelectorAll(copySelector)) button.hidden = false;
    let copyFeedback;
    let copyTimer;
    function clearCopyFeedback() {
        if (!copyFeedback) return;
        copyFeedback.button.textContent = copyFeedback.label;
        copyFeedback.button.removeAttribute("data-copied");
        copyFeedback = null;
    }
    catalog.addEventListener("click", async (event) => {
        const button = event.target.closest(copySelector);
        if (!button) return;
        const isFile = button.hasAttribute("data-copy-link");
        const value = isFile ? new URL(button.dataset.copyLink, document.baseURI).href : button.dataset.copy;
        try {
            await navigator.clipboard.writeText(value);
            window.clearTimeout(copyTimer);
            clearCopyFeedback();
            copyFeedback = { button, label: button.textContent };
            button.textContent = "کپی شد";
            button.setAttribute("data-copied", "");
            copyStatus.textContent = isFile ? "لینک فایل کپی شد." : "قاعده کپی شد.";
            copyTimer = window.setTimeout(() => {
                clearCopyFeedback();
                copyStatus.textContent = "";
            }, 1800);
        } catch {
            copyStatus.textContent = "کپی خودکار در این مرورگر در دسترس نیست.";
        }
    });
}

document.addEventListener("click", (event) => {
    if (downloads.open && !downloads.contains(event.target)) downloads.open = false;
});
downloads.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || !downloads.open) return;
    downloads.open = false;
    downloads.querySelector("summary").focus();
});

form.addEventListener("submit", (event) => event.preventDefault());
activateSearch().catch(() => {
    document.querySelector("#search-error").hidden = false;
});
