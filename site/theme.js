"use strict";

const themeKey = "iran-split-tunneling-theme";

function storedTheme() {
    try {
        const value = localStorage.getItem(themeKey);
        return value === "light" || value === "dark" ? value : "system";
    } catch {
        return "system";
    }
}

function applyTheme(value) {
    if (value === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = value;
}

let theme = storedTheme();
applyTheme(theme);

document.addEventListener("DOMContentLoaded", () => {
    const control = document.querySelector("[data-theme-control]");
    const systemTheme = window.matchMedia("(prefers-color-scheme: dark)");

    function syncSwitch() {
        control.checked = theme === "dark" || (theme === "system" && systemTheme.matches);
    }

    syncSwitch();
    control.closest("label").hidden = false;
    control.addEventListener("change", () => {
        theme = control.checked ? "dark" : "light";
        applyTheme(theme);
        try {
            localStorage.setItem(themeKey, theme);
        } catch {
            // Keep the selection for this page when browser storage is unavailable.
        }
    });
    window.addEventListener("storage", (event) => {
        if (event.key !== themeKey && event.key !== null) return;
        theme = storedTheme();
        applyTheme(theme);
        syncSwitch();
    });
    systemTheme.addEventListener("change", syncSwitch);
});
