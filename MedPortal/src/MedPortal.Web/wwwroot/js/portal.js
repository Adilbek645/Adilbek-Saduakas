const loading = document.querySelector("#portal-loading");
let loadingTimer;
const pending = new Map();

function showLoading() {
    clearTimeout(loadingTimer);
    loadingTimer = setTimeout(() => {
        if (loading) loading.hidden = false;
    }, 200);
}

document.addEventListener("click", (event) => {
    if (!(event.target instanceof Element)) return;
    const anchor = event.target.closest("a");
    if (anchor && anchor.origin === location.origin && !anchor.target &&
        !anchor.hasAttribute("download") && !anchor.getAttribute("href")?.startsWith("#") &&
        !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey && event.button === 0) {
        showLoading();
    }
    event.target.closest("[data-dismiss-toast]")?.closest(".toast")?.remove();
});

document.addEventListener("submit", (event) => {
    const button = event.submitter ?? event.target.querySelector("button[type=submit], button:not([type])");
    if (!(button instanceof HTMLButtonElement)) return;
    if (pending.has(button)) { event.preventDefault(); return; }
    pending.set(button, button.innerHTML);
    button.textContent = "Подождите…";
    button.setAttribute("aria-busy", "true");
    button.disabled = true;
    showLoading();
});

window.addEventListener("pageshow", () => {
    clearTimeout(loadingTimer);
    if (loading) loading.hidden = true;
    for (const [button, label] of pending) {
        button.innerHTML = label;
        button.removeAttribute("aria-busy");
        button.disabled = false;
    }
    pending.clear();
});

document.querySelector("[data-add-reading]")?.addEventListener("click", (event) => {
    const template = document.querySelector("#reading-template");
    const rows = document.querySelector("#lab-readings");
    if (!(template instanceof HTMLTemplateElement) || !rows || rows.children.length >= 24) return;
    const row = template.content.cloneNode(true);
    const index = rows.children.length;
    for (const input of row.querySelectorAll("input")) input.name = input.name.replace("__index__", index);
    row.querySelector("legend").textContent = "Показатель " + (index + 1);
    rows.append(row);
    rows.lastElementChild.querySelector("input")?.focus();
    if (rows.children.length >= 24) event.currentTarget.disabled = true;
});
