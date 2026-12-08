"use strict";

const themeKey = "iran-split-tunneling-theme";
const themeValues = new Set(["system", "light", "dark"]);

function storedTheme() {
    try {
        const value = localStorage.getItem(themeKey);
        return themeValues.has(value) ? value : "system";
    } catch {
        return "system";
    }
}

function applyTheme(value) {
    if (value === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = value;
}

applyTheme(storedTheme());

document.addEventListener("DOMContentLoaded", () => {
    const control = document.querySelector("[data-theme-control]");
    control.value = storedTheme();
    control.closest("label").hidden = false;
    control.addEventListener("change", () => {
        applyTheme(control.value);
        try {
            localStorage.setItem(themeKey, control.value);
        } catch {
            // Keep the selection for this page when browser storage is unavailable.
        }
    });
    window.addEventListener("storage", (event) => {
        if (event.key !== themeKey && event.key !== null) return;
        control.value = storedTheme();
        applyTheme(control.value);
    });
});
