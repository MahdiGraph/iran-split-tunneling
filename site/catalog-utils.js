export function normalized(text) {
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

export function parseAddress(value) {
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

export function pageNumbersToShow(current, total) {
    if (total <= 5) return Array.from({ length: total }, (_, index) => index + 1);
    const middle = Math.min(Math.max(current, 3), total - 2);
    return [1, middle - 1, middle, middle + 1, total];
}
