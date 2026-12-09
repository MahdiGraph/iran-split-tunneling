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

const v2ray = document.querySelector("[data-v2ray-manifest]");
if (v2ray && globalThis.crypto?.subtle) {
    const status = v2ray.querySelector('[role="status"]');
    v2ray.hidden = false;
    v2ray.addEventListener("click", async (event) => {
        const button = event.target.closest("button[data-v2ray-file]");
        if (!button) return;

        const controller = new AbortController();
        const timeout = window.setTimeout(() => controller.abort(), 90_000);
        async function fetchFile(url) {
            const response = await fetch(url, { signal: controller.signal });
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            return response;
        }

        async function verifyFile(data, profile) {
            const digest = await crypto.subtle.digest("SHA-256", data);
            const hash = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
            if (data.byteLength !== profile.bytes || hash !== profile.sha256) {
                throw new Error("Asset verification failed");
            }
        }

        const filename = button.dataset.v2rayFile;
        const localFile = button.dataset.localFile;
        button.disabled = true;
        status.textContent = `در حال ساخت ${filename}…`;
        try {
            const manifest = await (await fetchFile(v2ray.dataset.v2rayManifest)).json();
            const [upstream, local] = await Promise.all([
                fetchFile(new URL(filename, manifest.source.asset_base)).then(response => response.arrayBuffer()),
                fetchFile(localFile).then(response => response.arrayBuffer()),
            ]);
            await Promise.all([
                verifyFile(upstream, manifest.files[filename]),
                verifyFile(local, manifest.local_files[localFile.split("/").pop()]),
            ]);
            const link = document.createElement("a");
            link.href = URL.createObjectURL(new Blob([upstream, local], { type: "application/octet-stream" }));
            link.download = filename;
            v2ray.append(link);
            link.click();
            link.remove();
            const objectUrl = link.href;
            window.setTimeout(() => URL.revokeObjectURL(objectUrl), 60_000);
            status.textContent = `دانلود ${filename} شروع شد.`;
        } catch {
            status.textContent = `ساخت ${filename} انجام نشد. دوباره امتحان کنید یا از روش خط فرمان استفاده کنید.`;
        } finally {
            window.clearTimeout(timeout);
            button.disabled = false;
        }
    });
}
