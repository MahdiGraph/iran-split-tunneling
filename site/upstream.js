import { normalized, pageNumbersToShow } from "./catalog-utils.js";

const form = document.querySelector(".upstream-filters");
const type = form.elements.namedItem("type");
const group = form.elements.namedItem("group");
const search = form.elements.namedItem("q");
const sizes = document.querySelector("#page-size");
const results = document.querySelector("#upstream-results");
const count = document.querySelector("#result-count");
const empty = document.querySelector("#empty-results");
const error = document.querySelector("#upstream-error");
const inverseNote = document.querySelector("#inverse-note");
const pager = document.querySelector(".pagination");
const navigation = pager.querySelector("nav");
const numbers = pager.querySelector(".page-numbers");
const format = new Intl.NumberFormat("fa-IR");
const groupLabels = { IR: "ایران", "CATEGORY-IR": "دامنه‌های دستهٔ ایران" };
const labels = { 0: "عبارت", 1: "الگوی منظم", 2: "دامنه و زیردامنه", 3: "دامنهٔ دقیق", ipv4: "IPv4", ipv6: "IPv6" };
let worker;
let manifest;
let page = 1;
let timer;
let request = 0;
let moveFocus = false;

function currentProfile() {
    const name = type.value === "ip" ? "geoip.dat" : "geosite.dat";
    return { name, profile: manifest.files[name] };
}

function fillGroups(selected) {
    const { profile } = currentProfile();
    const tags = Object.keys(profile.groups).sort((left, right) => left.localeCompare(right, "en"));
    const pinned = Object.keys(groupLabels).filter(tag => tag in profile.groups);
    group.replaceChildren(...[...pinned, ...tags.filter(tag => !pinned.includes(tag))].map(tag => {
        const label = groupLabels[tag] ? `${groupLabels[tag]} · ${tag}` : tag;
        return new Option(`${label} · ${format.format(profile.groups[tag])}`, tag);
    }));
    group.value = Object.hasOwn(profile.groups, selected) ? selected : "IR";
    search.placeholder = type.value === "ip" ? "آی‌پی یا بازهٔ CIDR" : "دامنه یا متن قاعده";
}

function urlFor(number) {
    const url = new URL(location.href);
    for (const [name, value] of Object.entries({
        type: type.value === "site" ? "" : type.value,
        group: group.value === "IR" ? "" : group.value,
        q: search.value.trim(),
        page: number > 1 ? number : "",
        "per-page": sizes.value === "25" ? "" : sizes.value,
    })) {
        if (value) url.searchParams.set(name, value);
        else url.searchParams.delete(name);
    }
    return url;
}

function query({ loading = false, focus = false } = {}) {
    const { name, profile } = currentProfile();
    if (loading) {
        results.replaceChildren();
        pager.hidden = true;
        inverseNote.hidden = true;
        count.textContent = "در حال دریافت قواعد گروه…";
    }
    empty.hidden = true;
    error.hidden = true;
    results.setAttribute("aria-busy", "true");
    moveFocus = focus;
    worker.postMessage({
        id: ++request, url: manifest.source.asset_base + name, profile: { bytes: profile.bytes, sha256: profile.sha256 },
        type: type.value, tag: group.value, expectedCount: profile.groups[group.value],
        q: search.value, page, size: Number(sizes.value),
    });
}

function linkPage(link, target, pages) {
    if (target >= 1 && target <= pages) {
        link.href = urlFor(target);
        link.dataset.page = target;
        link.removeAttribute("aria-disabled");
    } else {
        link.removeAttribute("href");
        link.removeAttribute("data-page");
        link.setAttribute("aria-disabled", "true");
    }
}

function renderPager(pages, total) {
    pager.hidden = total <= 25;
    navigation.hidden = pages <= 1;
    if (pages <= 1) return;
    linkPage(navigation.querySelector('[data-page-step="previous"]'), page - 1, pages);
    linkPage(navigation.querySelector('[data-page-step="next"]'), page + 1, pages);
    const links = [];
    let previous = 0;
    for (const number of pageNumbersToShow(page, pages)) {
        if (number - previous > 1) {
            const gap = document.createElement("span");
            gap.textContent = "…";
            gap.setAttribute("aria-hidden", "true");
            links.push(gap);
        }
        const link = document.createElement("a");
        link.className = "page-link";
        link.textContent = format.format(number);
        link.setAttribute("aria-label", `صفحهٔ ${link.textContent}`);
        if (number === page) link.setAttribute("aria-current", "page");
        linkPage(link, number, pages);
        links.push(link);
        previous = number;
    }
    numbers.replaceChildren(...links);
}

function resultRow({ value, kind, attributes }) {
    const row = document.createElement("li");
    const rule = document.createElement("code");
    rule.dir = "ltr";
    rule.textContent = value;
    const meta = document.createElement("span");
    meta.className = "entry-meta";
    meta.textContent = labels[kind];
    if (attributes?.length) {
        const label = document.createElement("bdi");
        label.textContent = attributes.join("، ");
        meta.append(" · ", label);
    }
    row.append(rule, meta);
    return row;
}

function showError() {
    if (!worker) form.querySelector("fieldset").disabled = true;
    results.removeAttribute("aria-busy");
    results.replaceChildren();
    pager.hidden = true;
    inverseNote.hidden = true;
    count.textContent = "";
    error.hidden = false;
}

function render({ data }) {
    if (data.id !== request) return;
    if (data.error) {
        showError();
        return;
    }
    page = data.page;
    const url = urlFor(page);
    if (url.href !== location.href) history.replaceState(null, "", url);
    results.replaceChildren(...data.items.map(resultRow));
    results.removeAttribute("aria-busy");
    empty.hidden = data.total !== 0;
    inverseNote.hidden = !data.inverse;
    const size = Number(sizes.value);
    count.textContent = data.total === 0 ? "۰ قاعده" :
        `نمایش ${format.format((page - 1) * size + 1)} تا ${format.format(Math.min(page * size, data.total))} از ${format.format(data.total)} قاعده`;
    renderPager(data.pages, data.total);
    if (moveFocus) {
        count.focus({ preventScroll: true });
        count.scrollIntoView({ block: "start" });
    }
}

function readLocation() {
    clearTimeout(timer);
    const params = new URLSearchParams(location.search);
    type.value = params.get("type") === "ip" ? "ip" : "site";
    fillGroups((params.get("group") || "IR").toUpperCase());
    search.value = params.get("q") || "";
    const perPage = params.get("per-page");
    sizes.value = ["25", "50", "100"].includes(perPage) ? perPage : "25";
    const requested = normalized(params.get("page") || "");
    page = /^[1-9]\d*$/.test(requested) && Number.isSafeInteger(Number(requested)) ? Number(requested) : 1;
    query({ loading: true });
}

async function initialize() {
    count.textContent = "در حال دریافت فهرست گروه‌ها…";
    const response = await fetch(document.body.dataset.manifest);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    manifest = await response.json();
    worker = new Worker(document.body.dataset.worker, { type: "module" });
    worker.addEventListener("message", render);
    worker.addEventListener("error", () => {
        worker.terminate();
        worker = null;
        showError();
    });
    form.querySelector("fieldset").disabled = false;
    readLocation();
}

function changed(loading = false) {
    clearTimeout(timer);
    page = 1;
    query({ loading });
}

form.addEventListener("submit", event => event.preventDefault());
type.addEventListener("change", () => {
    fillGroups("IR");
    search.value = "";
    changed(true);
});
group.addEventListener("change", () => changed(true));
search.addEventListener("input", () => {
    clearTimeout(timer);
    request += 1;
    timer = setTimeout(changed, 150);
});
sizes.addEventListener("change", () => changed());
navigation.addEventListener("click", event => {
    const link = event.target.closest("a[data-page]");
    if (!link || event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
    event.preventDefault();
    const next = Number(link.dataset.page);
    if (next === page) return;
    clearTimeout(timer);
    page = next;
    history.pushState(null, "", urlFor(page));
    query({ focus: true });
});
document.querySelector("#upstream-retry").addEventListener("click", () => {
    if (worker) query({ loading: true });
    else initialize().catch(showError);
});
window.addEventListener("popstate", () => {
    if (worker) readLocation();
});
initialize().catch(showError);
