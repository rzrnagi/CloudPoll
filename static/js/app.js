// Add option fields dynamically on create form
(function () {
    const addBtn = document.getElementById("add-option");
    if (!addBtn) return;

    const container = document.getElementById("options-container");
    let count = 2;

    addBtn.addEventListener("click", function () {
        if (count >= 8) {
            addBtn.textContent = "Max 8 options";
            addBtn.disabled = true;
            return;
        }
        count++;
        const input = document.createElement("input");
        input.type = "text";
        input.name = "options";
        input.placeholder = `Option ${count}`;
        input.maxLength = 100;
        container.appendChild(input);
        input.focus();
    });
})();

// Copy poll URL to clipboard
function copyUrl() {
    const urlEl = document.getElementById("share-url");
    if (!urlEl) return;
    navigator.clipboard.writeText(urlEl.textContent.trim()).then(function () {
        const btn = document.querySelector('[onclick="copyUrl()"]');
        if (btn) {
            btn.textContent = "Copied!";
            setTimeout(() => { btn.textContent = "Copy Link"; }, 2000);
        }
    });
}

// Live-refresh results every 5 seconds on the results page
(function () {
    const container = document.getElementById("results-container");
    if (!container) return;

    const pollId = container.dataset.pollId;
    if (!pollId) return;

    function refresh() {
        fetch(`/api/poll/${pollId}`)
            .then(r => r.json())
            .then(data => {
                const rows = container.querySelectorAll(".result-row");
                const total = data.total || 0;

                rows.forEach((row, i) => {
                    const count = data.counts[i] || 0;
                    const pct = total > 0 ? (count / total * 100).toFixed(1) : 0;
                    row.querySelector(".result-bar").style.width = pct + "%";
                    row.querySelector(".result-stat").textContent = `${count} (${pct}%)`;
                });

                const hint = document.querySelector(".hint");
                if (hint) hint.textContent = `${total} vote${total !== 1 ? "s" : ""} total`;
            })
            .catch(() => {});
    }

    setInterval(refresh, 5000);
})();
