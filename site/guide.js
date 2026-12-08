"use strict";

if (navigator.clipboard?.writeText) {
    const status = document.querySelector("#guide-copy-status");
    for (const button of document.querySelectorAll(".guide-example button")) {
        const code = button.closest(".guide-example").querySelector("code");
        let timer;
        button.setAttribute("aria-label", "کپی نمونهٔ " + button.previousElementSibling.textContent);
        button.hidden = false;
        button.addEventListener("click", async () => {
            window.clearTimeout(timer);
            try {
                await navigator.clipboard.writeText(code.textContent.trim());
                button.textContent = "کپی شد";
                status.textContent = "نمونه کپی شد.";
            } catch {
                button.textContent = "کپی نشد";
                status.textContent = "متن نمونه را می‌توانید دستی انتخاب و کپی کنید.";
            }
            timer = window.setTimeout(() => {
                button.textContent = "کپی";
                status.textContent = "";
            }, 2000);
        });
    }
}
