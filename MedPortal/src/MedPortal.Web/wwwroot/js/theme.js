const root = document.documentElement;
const toggle = document.querySelector("[data-theme-toggle]");
const systemScheme = matchMedia("(prefers-color-scheme: dark)");

function isDark() {
    return root.dataset.theme ? root.dataset.theme === "dark" : systemScheme.matches;
}

function updateThemeButton() {
    toggle?.setAttribute("aria-pressed", String(isDark()));
}

try {
    const theme = localStorage.getItem("medportal-theme");
    if (theme === "dark" || theme === "light") root.dataset.theme = theme;
} catch { /* Keep the system preference if storage is unavailable. */ }
updateThemeButton();
systemScheme.addEventListener("change", updateThemeButton);

toggle?.addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark";
    try { localStorage.setItem("medportal-theme", root.dataset.theme); } catch { }
    updateThemeButton();
});
