/**
 * Surge Panel Script: DNS Flush & Latency Monitor (Self-hosted)
 * Improvements:
 * - Safe $argument query parser (defaults server=false to avoid leaking private DoH URLs)
 * - Full try/catch protection around $httpAPI calls (prevents NaNms on network switch)
 * - Shows cached DNS entry count, flush confirmation, and HH:MM:SS timestamp
 */

!(async () => {
    const args = parseArgs(typeof $argument !== "undefined" ? $argument : "");
    const panel = {
        title: args.title || "DNS Flush",
        icon: args.icon || "bolt.horizontal.circle",
        "icon-color": args.color || "#34C759",
    };
    const showServer = args.server === "true";
    const isButton = typeof $trigger !== "undefined" && $trigger === "button";

    let cacheCount = null;
    let servers = [];
    try {
        const dnsInfo = await httpAPI("/v1/dns", "GET");
        const dnsCache = Array.isArray(dnsInfo && dnsInfo.dnsCache) ? dnsInfo.dnsCache : [];
        cacheCount = dnsCache.length;
        if (showServer && dnsCache.length > 0) {
            servers = [...new Set(dnsCache.map((d) => d && d.server).filter(Boolean))];
        }
    } catch (_) {
        // Ignore DNS cache read failure so latency check can still run
    }

    let flushed = false;
    if (isButton) {
        try {
            await httpAPI("/v1/dns/flush", "POST");
            flushed = true;
        } catch (err) {
            panel["icon-color"] = "#FF3B30";
            panel.content = `清理失败: ${formatError(err)}`;
            $done(panel);
            return;
        }
    }

    let delayText = "超时/不可用";
    try {
        const res = await httpAPI("/v1/test/dns_delay", "POST");
        if (res && typeof res.delay === "number" && Number.isFinite(res.delay) && res.delay >= 0) {
            delayText = `${Math.round(res.delay * 1000)}ms`;
        } else {
            panel["icon-color"] = "#FF9500";
        }
    } catch (_) {
        panel["icon-color"] = "#FF9500";
    }

    const lines = [];
    if (flushed) {
        const prevText = cacheCount !== null ? ` (原 ${cacheCount} 条)` : "";
        lines.push(`已清空缓存${prevText}`);
        lines.push(`DNS 延迟: ${delayText} · ${formatTime()}`);
    } else {
        const countText = cacheCount !== null ? ` · 缓存 ${cacheCount} 条` : "";
        lines.push(`DNS 延迟: ${delayText}${countText}`);
    }
    if (showServer && servers.length > 0) {
        lines.push(`server:\n${servers.join("\n")}`);
    }

    panel.content = lines.join("\n");
    $done(panel);
})();

function parseArgs(raw) {
    const out = {};
    if (!raw || typeof raw !== "string") return out;
    for (const part of raw.split("&")) {
        const idx = part.indexOf("=");
        if (idx <= 0) continue;
        const key = part.slice(0, idx).trim();
        const val = part.slice(idx + 1).trim();
        if (key) out[key] = val;
    }
    return out;
}

function formatTime() {
    const d = new Date();
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function formatError(err) {
    if (!err) return "未知错误";
    if (typeof err === "string") return err;
    return err.message || err.error || JSON.stringify(err);
}

function httpAPI(path = "", method = "POST", body = null) {
    return new Promise((resolve, reject) => {
        $httpAPI(method, path, body, (result) => {
            if (result && result.error) {
                reject(result.error);
            } else {
                resolve(result);
            }
        });
    });
}
