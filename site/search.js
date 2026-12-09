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
const pagination = results.querySelector(".pagination");
const pageSize = pagination.querySelector("#page-size");
const pageNavigation = pagination.querySelector(".page-navigation");
const pageNumbers = pagination.querySelector(".page-numbers");
const previousPage = pagination.querySelector('[data-page-step="previous"]');
const nextPage = pagination.querySelector('[data-page-step="next"]');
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

function pageNumbersToShow(current, total) {
    if (total <= 5) return Array.from({ length: total }, (_, index) => index + 1);
    const middle = Math.min(Math.max(current, 3), total - 2);
    return [1, middle - 1, middle, middle + 1, total];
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

    const defaultPageSize = pageSize.value;
    let page;
    let values;
    let matches;
    let updateTimer;
    let visibleRows = index.map(({ row }) => row);

    function readLocation() {
        const params = new URLSearchParams(location.search);
        form.reset();
        wildcards.checked = params.get("wildcards") !== "hide";
        for (const name of fields) {
            const field = form.elements.namedItem(name);
            const value = params.get(name);
            if (value && (!field.options || Array.from(field.options).some((option) => option.value === value))) {
                field.value = value;
            }
        }
        const size = params.get("per-page");
        pageSize.value = Array.from(pageSize.options).some((option) => option.value === size) ? size : defaultPageSize;
        const requested = normalized(params.get("page") ?? "");
        page = /^[1-9]\d*$/.test(requested) ? Number(requested) : 1;
    }

    function filterResults() {
        const type = form.elements.namedItem("type");
        if (wildcardOption) wildcardOption.disabled = !wildcards.checked;
        if (!wildcards.checked && type.value === "wildcard") type.value = "";
        values = Object.fromEntries(fields.map((name) => [name, form.elements.namedItem(name).value.trim()]));
        const terms = normalized(values.q).split(/\s+/).filter(Boolean)
            .map((text) => ({ text, address: parseAddress(text), hostname: hostnameTerm(text) }));
        matches = index.filter(({ entry, text, range, suffix }) => (!values.category || values.category === entry.category)
            && (!values.type || values.type === entry.type)
            && (wildcards.checked || entry.type !== "wildcard")
            && (!values.necessity || values.necessity === entry.necessity)
            && terms.every((term) => term.address
                ? range?.bits === term.address.bits && (term.address.number >> range.shift) === range.network
                : text.includes(term.text) || Boolean(suffix && term.hostname?.endsWith(suffix))));
        const hasFilters = !wildcards.checked || Object.values(values).some(Boolean);
        reset.hidden = !hasFilters || matches.length === 0;
        emptyReset.hidden = !hasFilters;
    }

    function urlForPage(number) {
        const url = new URL(location.href);
        const params = url.searchParams;
        for (const [name, value] of Object.entries({
            ...values,
            wildcards: wildcards.checked ? "" : "hide",
            page: number > 1 ? number : "",
            "per-page": pageSize.value === defaultPageSize ? "" : pageSize.value,
        })) {
            if (value) params.set(name, value);
            else params.delete(name);
        }
        return url;
    }

    function replaceLocation() {
        const url = urlForPage(page);
        if (url.href !== location.href) history.replaceState(null, "", url);
    }

    function renderPage() {
        const size = Number(pageSize.value);
        const total = matches.length;
        const pages = Math.max(1, Math.ceil(total / size));
        page = Math.min(page, pages);
        const start = (page - 1) * size;
        const end = Math.min(start + size, total);
        const nextRows = new Set(matches.slice(start, end).map(({ row }) => row));
        for (const row of visibleRows) {
            if (!nextRows.has(row)) row.hidden = true;
        }
        for (const row of nextRows) row.hidden = false;
        visibleRows = nextRows;

        const filteredCount = formatNumber.format(total);
        let label = `${filteredCount} مقصد`;
        if (pages > 1) {
            label = `نمایش ${formatNumber.format(start + 1)} تا ${formatNumber.format(end)} از ${filteredCount} مقصد`;
        } else if (total !== index.length) {
            label = `${filteredCount} از ${formatNumber.format(index.length)} مقصد`;
        }
        if (count.textContent !== label) count.textContent = label;
        resultHead.hidden = total === 0;
        empty.hidden = total !== 0;
        pagination.hidden = total <= Number(defaultPageSize);
        pageNavigation.hidden = pages === 1;
        if (pages === 1) return;

        for (const [link, number] of [[previousPage, page - 1], [nextPage, page + 1]]) {
            if (number >= 1 && number <= pages) {
                link.href = urlForPage(number).href;
                link.removeAttribute("aria-disabled");
            } else {
                link.removeAttribute("href");
                link.setAttribute("aria-disabled", "true");
            }
        }
        const links = [];
        let last = 0;
        for (const number of pageNumbersToShow(page, pages)) {
            if (number - last > 1) {
                const gap = document.createElement("span");
                gap.setAttribute("aria-hidden", "true");
                gap.textContent = "…";
                links.push(gap);
            }
            const link = document.createElement("a");
            link.className = "page-link";
            link.href = urlForPage(number).href;
            link.textContent = formatNumber.format(number);
            link.setAttribute("aria-label", `صفحهٔ ${link.textContent}`);
            if (number === page) link.setAttribute("aria-current", "page");
            links.push(link);
            last = number;
        }
        pageNumbers.replaceChildren(...links);
    }

    function showFilters() {
        filterResults();
        renderPage();
    }

    function restoreLocation() {
        window.clearTimeout(updateTimer);
        readLocation();
        showFilters();
        replaceLocation();
    }

    restoreLocation();
    controls.disabled = false;
    wildcards.disabled = false;
    form.addEventListener("input", () => {
        window.clearTimeout(updateTimer);
        page = 1;
        showFilters();
        updateTimer = window.setTimeout(replaceLocation, 250);
    });
    function clearFilters() {
        window.clearTimeout(updateTimer);
        form.reset();
        page = 1;
        showFilters();
        replaceLocation();
        form.elements.namedItem("q").focus();
    }
    reset.addEventListener("click", clearFilters);
    emptyReset.addEventListener("click", clearFilters);
    pageSize.addEventListener("change", () => {
        window.clearTimeout(updateTimer);
        page = 1;
        renderPage();
        replaceLocation();
    });
    pageNavigation.addEventListener("click", (event) => {
        const link = event.target.closest("a[href]");
        if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        window.clearTimeout(updateTimer);
        replaceLocation();
        if (link.href === location.href) return;
        history.pushState(null, "", link.href);
        page = Number(new URL(location.href).searchParams.get("page") ?? 1);
        renderPage();
        count.focus({ preventScroll: true });
        count.scrollIntoView({ block: "start" });
    });
    window.addEventListener("popstate", restoreLocation);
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
