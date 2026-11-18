const pendingButtons = new Map();

document.addEventListener("submit", (event) => {
    const button = event.submitter ?? event.target.querySelector("button");
    if (!(button instanceof HTMLButtonElement)) return;

    if (pendingButtons.has(button)) {
        event.preventDefault();
        return;
    }

    pendingButtons.set(button, button.textContent);
    button.textContent = "Подождите…";
    button.setAttribute("aria-busy", "true");
    button.disabled = true;
});

window.addEventListener("pageshow", () => {
    for (const [button, label] of pendingButtons) {
        button.textContent = label;
        button.removeAttribute("aria-busy");
        button.disabled = false;
    }
    pendingButtons.clear();
});
