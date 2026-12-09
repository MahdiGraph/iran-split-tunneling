import { catalogPage, normalized, pageNumbersToShow, parseAddress } from "./catalog-utils.js";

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
const fields = ["q", "category", "type", "necessity", "group"].filter((name) => form.elements.namedItem(name));
const formatNumber = new Intl.NumberFormat("fa-IR");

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


const staticRows = document.querySelector("#static-rows");
const pageRows = document.querySelector("#result-page");
const group = form.elements.namedItem("group");
const sourceNotice = document.querySelector("#source-notice");
const sourceStatus = document.querySelector("#source-status");
const sourceRetry = document.querySelector("#source-retry");

const upstreamTemplate = document.createElement("template");
upstreamTemplate.innerHTML = `
        <div class="entry" data-source="chocolate4u">
            <details>
                <summary>
                    <span class="entry-name">Chocolate4U<bdi class="entry-meta"></bdi></span>
                    <span class="entry-address"><code dir="ltr"></code><span class="entry-meta"></span></span>
                    <span class="badge">قاعدهٔ منبع</span><span class="entry-toggle" aria-hidden="true"></span>
                </summary>
                <div class="entry-detail"><p></p></div>
            </details>
            <button class="copy-link catalog-button" type="button">کپی</button>
        </div>`;

function upstreamRow(rule) {
    const row = upstreamTemplate.content.firstElementChild.cloneNode(true);
    const kinds = { 0: "عبارت", 1: "الگوی منظم", 2: "دامنه و زیردامنه", 3: "دامنهٔ دقیق" };
    const kind = rule.domainType === undefined ? labelFor("type", rule.type) : kinds[rule.domainType];
    row.dataset.entry = `upstream:${rule.tag}:${rule.type}:${rule.value}`;
    row.querySelector("bdi").textContent = rule.tag;
    row.querySelector("code").textContent = rule.value;
    row.querySelector(".entry-address .entry-meta").textContent = kind;
    const details = row.querySelector(".entry-detail p");
    details.textContent = `گروه ${rule.tag} در نسخهٔ ثبت‌شدهٔ Chocolate4U.`;
    if (rule.inverse) details.append(" این گروه با تطبیق معکوس به کار می‌رود.");
    if (rule.attributes?.length) {
        const attributes = document.createElement("bdi");
        attributes.textContent = rule.attributes.join("، ");
        details.append(" ویژگی‌ها ", attributes);
    }
    const copy = row.querySelector("button");
    copy.hidden = !navigator.clipboard?.writeText;
    copy.dataset.copy = rule.value;
    copy.setAttribute("aria-label", `کپی ${rule.value}`);
    return row;
}

async function loadUpstream() {
    const response = await fetch(document.body.dataset.manifest, { cache: "no-cache" });
    if (!response.ok) throw new Error("Upstream index could not be loaded");
    const manifest = await response.json();
    const profiles = [["site", "geosite.dat"], ["ip", "geoip.dat"]].map(([kind, file]) => {
        const { bytes, sha256, groups } = manifest.files[file];
        return { kind, url: manifest.source.asset_base + file, bytes, sha256, groups };
    });
    const tags = [...new Set(profiles.flatMap(profile => Object.keys(profile.groups)))].sort();
    const pinned = ["IR", "CATEGORY-IR"].filter(tag => tags.includes(tag));
    for (const tag of [...pinned, ...tags.filter(tag => !pinned.includes(tag))]) {
        const label = tag === "IR" ? "ایران · IR" : tag === "CATEGORY-IR" ? "دستهٔ ایران · CATEGORY-IR" : tag;
        group.add(new Option(label, tag));
    }
    const worker = new Worker(document.body.dataset.worker, { type: "module" });
    worker.postMessage({ profiles });
    return worker;
}

async function activateSearch() {
    const upstream = group ? loadUpstream().catch(() => null) : Promise.resolve(null);
    const response = await fetch(document.body.dataset.dataset, { cache: "no-cache" });
    if (!response.ok) throw new Error("Dataset could not be loaded");
    const { entries } = await response.json();
    const scope = document.body.dataset.category;
    const rows = new Map(Array.from(staticRows.querySelectorAll("[data-entry]"), (row) => [row.dataset.entry, row]));
    const index = entries.filter((entry) => !scope || entry.category === scope).map((entry) => ({
        entry,
        row: rows.get(entry.type + ":" + entry.value),
        range: indexedRange(entry),
        suffix: entry.type === "wildcard" ? entry.value.slice(1) : null,
        text: normalized([
            entry.value, entry.name, entry.name_fa, entry.reason_fa,
            labelFor("category", entry.category), labelFor("type", entry.type), labelFor("necessity", entry.necessity),
        ].filter(Boolean).join(" ")),
    }));
    if (index.length !== rows.size || index.some(({ row }) => !row)) {
        throw new Error("The published dataset and catalog differ");
    }

    const worker = await upstream;
    const defaultPageSize = pageSize.value;
    let page;
    let values;
    let matches;
    let terms;
    let request = 0;
    let timer;
    let moveFocus = false;
    let workerUnavailable = !worker;
    let sourceFailed = false;

    function readLocation() {
        const params = new URLSearchParams(location.search);
        form.reset();
        wildcards.checked = params.get("wildcards") !== "hide";
        for (const name of fields) {
            const field = form.elements.namedItem(name);
            let value = params.get(name);
            if (name === "group" && value && !["local", "upstream"].includes(value)) value = value.toUpperCase();
            if (value && (!field.options || Array.from(field.options).some((option) => option.value === value))) {
                field.value = value;
            }
        }
        const size = params.get("per-page");
        pageSize.value = Array.from(pageSize.options).some((option) => option.value === size) ? size : defaultPageSize;
        const input = normalized(params.get("page") ?? "");
        page = /^[1-9]\d*$/.test(input) ? Number(input) : 1;
    }

    function filterResults() {
        const type = form.elements.namedItem("type");
        if (wildcardOption) wildcardOption.disabled = !wildcards.checked;
        if (!wildcards.checked && type.value === "wildcard") type.value = "";
        values = Object.fromEntries(fields.map((name) => [name, form.elements.namedItem(name).value.trim()]));
        terms = normalized(values.q).split(/\s+/).filter(Boolean)
            .map((text) => ({ text, address: parseAddress(text), hostname: hostnameTerm(text) }));
        const includeLocal = !values.group || values.group === "local";
        matches = includeLocal ? index.filter(({ entry, text, range, suffix }) => (!values.category || values.category === entry.category)
            && (!values.type || values.type === entry.type || (values.type === "ip" && range) || (values.type === "site" && !range))
            && (wildcards.checked || entry.type !== "wildcard")
            && (!values.necessity || values.necessity === entry.necessity)
            && terms.every((term) => term.address
                ? range?.bits === term.address.bits && (term.address.number >> range.shift) === range.network
                : text.includes(term.text) || Boolean(suffix && term.hostname?.endsWith(suffix)))) : [];
    }

    function urlForPage(number) {
        const url = new URL(location.href);
        for (const [name, value] of Object.entries({
            ...values,
            wildcards: wildcards.checked ? "" : "hide",
            page: number > 1 ? number : "",
            "per-page": pageSize.value === defaultPageSize ? "" : pageSize.value,
        })) {
            if (value) url.searchParams.set(name, value);
            else url.searchParams.delete(name);
        }
        return url;
    }

    function replaceLocation() {
        const url = urlForPage(page);
        if (url.href !== location.href) history.replaceState(null, "", url);
    }

    function renderPage(remoteCount, remoteRows, pending = false) {
        const view = catalogPage(matches.length, remoteCount, page, Number(pageSize.value));
        if (!pending) page = view.page;
        let remoteIndex = 0;
        pageRows.replaceChildren(...view.order.map(({ local, index }) => local
            ? matches[index].row : upstreamRow(remoteRows[remoteIndex++])));

        const formatted = formatNumber.format(view.total);
        const label = view.pages > 1
            ? `نمایش ${formatNumber.format(view.start + 1)} تا ${formatNumber.format(view.end)} از ${formatted} قاعده`
            : `${formatted} قاعده`;
        if (count.textContent !== label) count.textContent = label;
        resultHead.hidden = view.total === 0;
        empty.hidden = pending || sourceFailed || view.total > 0;
        const hasFilters = !wildcards.checked || Object.values(values).some(Boolean);
        reset.hidden = !hasFilters || view.total === 0;
        emptyReset.hidden = !hasFilters;
        pagination.hidden = pending || view.total <= Number(defaultPageSize);
        pageNavigation.hidden = view.pages === 1;
        if (pending || view.pages === 1) return;

        for (const [link, number] of [[previousPage, page - 1], [nextPage, page + 1]]) {
            if (number >= 1 && number <= view.pages) {
                link.href = urlForPage(number).href;
                link.removeAttribute("aria-disabled");
            } else {
                link.removeAttribute("href");
                link.setAttribute("aria-disabled", "true");
            }
        }
        const links = [];
        let last = 0;
        for (const number of pageNumbersToShow(page, view.pages)) {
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

    function sourceMessage(message, retry = false) {
        sourceNotice.hidden = !message;
        sourceStatus.textContent = message;
        sourceRetry.hidden = !retry;
    }

    function focusResults() {
        count.focus({ preventScroll: true });
        count.scrollIntoView({ block: "start" });
    }

    function refresh({ debounce = 0, focus = false } = {}) {
        window.clearTimeout(timer);
        const id = ++request;
        moveFocus = focus;
        filterResults();
        const includeUpstream = group && values.group !== "local" && !values.category && !values.necessity;
        sourceFailed = includeUpstream && workerUnavailable;
        if (!includeUpstream || workerUnavailable) {
            sourceMessage(sourceFailed ? "دریافت قواعد Chocolate4U انجام نشد." : "", sourceFailed);
            renderPage(0, []);
            replaceLocation();
            if (focus) focusResults();
            return;
        }

        sourceMessage("در حال بررسی قواعد Chocolate4U…");
        if (!focus) renderPage(0, [], true);
        replaceLocation();
        const send = () => worker.postMessage({
            id, localCount: matches.length, page, size: Number(pageSize.value),
            filters: {
                group: ["", "upstream"].includes(values.group) ? "" : values.group,
                type: values.type, wildcards: wildcards.checked, terms,
            },
        });
        if (debounce) timer = window.setTimeout(send, debounce);
        else send();
    }

    if (worker) {
        worker.addEventListener("message", ({ data }) => {
            if (data.id !== request) return;
            sourceFailed = Boolean(data.error);
            sourceMessage(sourceFailed ? "دریافت قواعد Chocolate4U انجام نشد." : "", sourceFailed);
            renderPage(data.total ?? 0, data.rows ?? []);
            replaceLocation();
            if (moveFocus) focusResults();
        });
        worker.addEventListener("error", () => {
            workerUnavailable = true;
            sourceFailed = true;
            sourceMessage("دریافت قواعد Chocolate4U انجام نشد.", true);
            renderPage(0, []);
        });
    }

    function restoreLocation() {
        readLocation();
        refresh();
    }
    staticRows.hidden = true;
    pageRows.hidden = false;
    restoreLocation();
    controls.disabled = false;
    wildcards.disabled = false;
    form.addEventListener("input", (event) => {
        if (group && event.target === group && !["", "local"].includes(group.value)) {
            form.elements.namedItem("category").value = "";
            form.elements.namedItem("necessity").value = "";
        }
        if (group && event.target.value && ["category", "necessity"].includes(event.target.name)
            && !["", "local"].includes(group.value)) group.value = "local";
        page = 1;
        refresh({ debounce: event.target.name === "q" ? 300 : 0 });
    });
    function clearFilters() {
        form.reset();
        page = 1;
        refresh();
        form.elements.namedItem("q").focus();
    }
    reset.addEventListener("click", clearFilters);
    emptyReset.addEventListener("click", clearFilters);
    pageSize.addEventListener("change", () => {
        page = 1;
        refresh();
    });
    pageNavigation.addEventListener("click", (event) => {
        const link = event.target.closest("a[href]");
        if (!link || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        if (link.href === location.href) return;
        history.pushState(null, "", link.href);
        page = Number(new URL(location.href).searchParams.get("page") ?? 1);
        refresh({ focus: true });
    });
    sourceRetry.addEventListener("click", () => workerUnavailable ? location.reload() : refresh());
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
