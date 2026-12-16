(() => {
    const root = document.documentElement;
    const toggle = document.getElementById("darkModeToggle");
    let darkMode = root.dataset.bsTheme === "dark";

    try {
        darkMode = window.localStorage.getItem("darkMode") === "enabled";
    } catch (error) {
        // Theme switching still works for this page when storage is unavailable.
    }

    root.dataset.bsTheme = darkMode ? "dark" : "light";

    if (!toggle) {
        return;
    }

    toggle.checked = darkMode;
    toggle.addEventListener("change", () => {
        root.dataset.bsTheme = toggle.checked ? "dark" : "light";
        try {
            window.localStorage.setItem("darkMode", toggle.checked ? "enabled" : "disabled");
        } catch (error) {
            // Do not block the theme toggle when storage is unavailable.
        }
    });
})();
