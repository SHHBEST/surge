/**
 * Surge Panel Script: Profile Reload (Self-hosted)
 * Improvements:
 * - Guards POST /v1/profiles/reload behind $trigger === "button" so passive panel renders never reload
 * - Checks res.error and reports clear success/failure state with HH:MM:SS timestamp
 * - Supports notify=true|false (default false to prevent noisy repeat notifications)
 */

!(async () => {
    const args = parseArgs(typeof $argument !== "undefined" ? $argument : "");
    const title = args.title || "配置重载";
    const panel = {
        title,
        icon: args.icon || "arrow.clockwise.circle",
        "icon-color": args.color || "#5AC8FA",
    };
    const enableNotify = args.notify === "true";
    const isButton = typeof $trigger !== "undefined" && $trigger === "button";

    if (isButton) {
        try {
            await httpAPI("/v1/profiles/reload", "POST", {});
            const ts = formatTime();
            panel.content = `配置重载成功 · ${ts}`;
            if (enableNotify && typeof $notification !== "undefined") {
                $notification.post(title, "配置重载成功", ts);
            }
        } catch (err) {
            panel["icon-color"] = "#FF3B30";
            panel.content = `重载失败: ${formatError(err)}`;
            if (enableNotify && typeof $notification !== "undefined") {
                $notification.post(title, "配置重载失败", formatError(err));
            }
        }
        $done(panel);
        return;
    }

    let profileName = "";
    try {
        const current = await httpAPI("/v1/profiles/current", "GET");
        if (current && current.name) {
            profileName = current.name;
        }
    } catch (_) {
        // Fallback silently to generic prompt
    }

    panel.content = profileName
        ? `当前配置: ${profileName}\n点击面板立即重载`
        : "点击面板立即重载配置";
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
