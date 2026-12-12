const root = document.documentElement;
const toggle = document.getElementById("theme-toggle");
const icon = toggle?.querySelector(".theme-icon");

function applyTheme(theme) {
    root.dataset.theme = theme;
    localStorage.setItem("library-theme", theme);

    if (toggle && icon) {
        const isDark = theme === "dark";
        icon.textContent = isDark ? "☀" : "☾";
        toggle.setAttribute("aria-label", isDark ? "Switch to light mode" : "Switch to dark mode");
    }
}

applyTheme(root.dataset.theme || "light");

toggle?.addEventListener("click", () => {
    applyTheme(root.dataset.theme === "dark" ? "light" : "dark");
});
