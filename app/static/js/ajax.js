(() => {
    "use strict";

    // AJAX partial updates for mutating forms on the dashboard.
    // Submits via fetch, keeps buttons disabled in flight (no double-submit),
    // swaps the rendered task panel in place (no full page reload).
    //
    // Coordination with service-warmup.js:
    //   - If the form is currently warming (dataset.warming === "true"),
    //     service-warmup owns this submit; ajax.js steps aside.
    //   - After warm-up, service-warmup sets dataset.serviceReady="true" and
    //     re-triggers submit; ajax.js then takes over and submits via fetch.

    const TASK_PANEL_SELECTOR = "#task-panel";
    const TOAST_CONTAINER_ID = "ajax-toast-container";

    function ensureToastContainer() {
        let container = document.getElementById(TOAST_CONTAINER_ID);
        if (!container) {
            container = document.createElement("div");
            container.id = TOAST_CONTAINER_ID;
            container.className = "position-fixed bottom-0 end-0 p-3";
            container.style.zIndex = "1060";
            document.body.appendChild(container);
        }
        return container;
    }

    function showToast(message, kind = "success") {
        const container = ensureToastContainer();
        const el = document.createElement("div");
        const isError = kind === "error";
        el.className = `alert alert-dismissible fade show ${isError ? "tm-alert-error" : "tm-alert-success"}`;
        el.setAttribute("role", isError ? "alert" : "status");
        el.setAttribute("aria-live", "polite");
        el.innerHTML = `
            <div class="d-flex align-items-center gap-2">
                <div>${message}</div>
            </div>
            <button type="button" class="btn-close btn-sm" data-bs-dismiss="alert" aria-label="Dismiss"></button>
        `;
        container.appendChild(el);
        setTimeout(() => {
            try { el.remove(); } catch { /* already removed */ }
        }, 5000);
    }

    function setButtonsDisabled(form, disabled) {
        const buttons = [...form.querySelectorAll('button[type="submit"], input[type="submit]')];
        buttons.forEach((button) => {
            button.disabled = disabled;
        });
    }

    function swapTaskPanel(html) {
        const panel = document.querySelector(TASK_PANEL_SELECTOR);
        if (!panel || !html) return;
        const temp = document.createElement("div");
        temp.innerHTML = html;
        const next = temp.querySelector(TASK_PANEL_SELECTOR);
        if (next) {
            panel.replaceWith(next);
        } else {
            panel.innerHTML = next ? next.innerHTML : html;
        }
    }

    async function ajaxSubmit(form) {
        const submitter = null;
        setButtonsDisabled(form, true);

        try {
            const response = await fetch(form.action, {
                method: "POST",
                headers: {
                    "X-Requested-With": "XMLHttpRequest",
                    Accept: "application/json",
                },
                body: new FormData(form),
            });

            const contentType = response.headers.get("content-type") || "";
            if (!contentType.includes("application/json")) {
                // Non-JSON response (e.g. a redirect to login): fall back to full navigation.
                window.location.href = form.action;
                return;
            }

            const payload = await response.json();

            if (payload.ok) {
                showToast(payload.message || "Done.", "success");
                if (payload.html) {
                    swapTaskPanel(payload.html);
                }
                if (payload.redirect && !payload.html) {
                    window.location.href = payload.redirect;
                }
            } else {
                showToast(payload.message || "Something went wrong.", "error");
            }
        } catch (err) {
            showToast("Request failed. Please try again.", "error");
        } finally {
            setButtonsDisabled(form, false);
        }
    }

    // Event delegation so forms swapped in by ajax.js (partial updates) stay AJAX-enabled.
    document.addEventListener("submit", async (event) => {
        const form = event.target.closest("form[data-ajax='1']");
        if (!form) return;

        // Let service-warmup.js own the first submit while the service wakes.
        if (form.dataset.warming === "true") return;

        event.preventDefault();

        // If service-warmup already cleared this form, proceed with AJAX.
        if (form.dataset.serviceReady === "true") {
            delete form.dataset.serviceReady;
        }

        await ajaxSubmit(form);
    });
})();
