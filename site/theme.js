"use strict";

const themeKey = "iran-split-tunneling-theme";
const themeRoot = document.documentElement;

function storedTheme() {
    try {
        return localStorage.getItem(themeKey) === "dark" ? "dark" : "light";
    } catch {
        return "light";
    }
}

themeRoot.dataset.theme = storedTheme();

document.addEventListener("DOMContentLoaded", () => {
    const control = document.querySelector("[data-theme-control]");
    control.checked = themeRoot.dataset.theme === "dark";
    control.closest("label").hidden = false;
    control.addEventListener("change", () => {
        const theme = control.checked ? "dark" : "light";
        themeRoot.dataset.theme = theme;
        try {
            localStorage.setItem(themeKey, theme);
        } catch {
            // Keep the selection for this page when browser storage is unavailable.
        }
    });
    window.addEventListener("storage", (event) => {
        if (event.key !== themeKey && event.key !== null) return;
        const theme = storedTheme();
        themeRoot.dataset.theme = theme;
        control.checked = theme === "dark";
    });
});
