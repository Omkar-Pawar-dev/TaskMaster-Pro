(() => {
    const status = document.getElementById("service-wake-status");
    if (!status || !window.fetch) return;

    const retryIntervalMs = 2000;
    const slowNoticeDelayMs = 2500;
    const healthRequestTimeoutMs = 10000;
    const maximumWaitMs = 120000;

    function delay(milliseconds) {
        return new Promise((resolve) => window.setTimeout(resolve, milliseconds));
    }

    function showStatus(message, retry) {
        status.replaceChildren(document.createTextNode(message));
        if (retry) {
            const button = document.createElement("button");
            button.type = "button";
            button.className = "btn btn-sm btn-outline-primary ms-2";
            button.textContent = "Retry connection";
            button.addEventListener("click", retry, { once: true });
            status.append(" ", button);
        }
        status.classList.remove("d-none");
    }

    async function waitForHealthyService(onSlow) {
        const startedAt = Date.now();
        let slowNoticeShown = false;

        while (Date.now() - startedAt < maximumWaitMs) {
            const controller = new AbortController();
            const requestTimeout = window.setTimeout(
                () => controller.abort(),
                healthRequestTimeoutMs
            );
            try {
                const response = await fetch("/healthz", {
                    cache: "no-store",
                    headers: { Accept: "application/json" },
                    signal: controller.signal
                });
                if (response.ok && (await response.json()).status === "ok") return true;
            } catch {
                // A failed health request is safe to retry; no form data has been sent.
            } finally {
                window.clearTimeout(requestTimeout);
            }

            if (!slowNoticeShown && Date.now() - startedAt >= slowNoticeDelayMs) {
                slowNoticeShown = true;
                onSlow();
            }
            await delay(retryIntervalMs);
        }
        return false;
    }

    document.querySelectorAll('form[method="POST" i]').forEach((form) => {
        form.addEventListener("submit", async (event) => {
            if (form.dataset.serviceReady === "true") {
                delete form.dataset.serviceReady;
                return;
            }
            event.preventDefault();
            if (form.dataset.warming === "true") return;

            const submitter = event.submitter;
            const submitButtons = [...form.querySelectorAll('button[type="submit"], input[type="submit"]')];
            const disabledStates = submitButtons.map((button) => button.disabled);
            const restoreButtons = () => {
                submitButtons.forEach((button, index) => {
                    button.disabled = disabledStates[index];
                });
            };

            const resumeSubmission = () => {
                form.dataset.serviceReady = "true";
                if (submitter && submitter.form === form) {
                    form.requestSubmit(submitter);
                } else {
                    form.requestSubmit();
                }
            };

            const checkAndSubmit = async () => {
                form.dataset.warming = "true";
                submitButtons.forEach((button) => {
                    button.disabled = true;
                });
                status.classList.add("d-none");

                const ready = await waitForHealthyService(() => {
                    showStatus(
                        "The free service may be waking after idle. Keep this page open; your form has not been sent.",
                        null
                    );
                });

                delete form.dataset.warming;
                // Keep submit buttons disabled after /healthz resolves so a
                // slow connection cannot trigger a double-submit 404. Buttons
                // are re-enabled by the page reload (non-AJAX forms) or by
                // ajax.js after the fetch completes (AJAX forms).
                if (ready) {
                    status.classList.add("d-none");
                    resumeSubmission();
                    return;
                }

                showStatus(
                    "The service is still unavailable. Your form was not sent.",
                    () => {
                        checkAndSubmit();
                    }
                );
            };

            await checkAndSubmit();
        });
    });
})();
