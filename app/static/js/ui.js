(() => {
    // Light / Dark theme toggle with localStorage persistence (CSP-safe, no inline JS)
    const THEME_KEY = "tm-theme";
    const root = document.documentElement;
    const themeButtons = document.querySelectorAll("[data-theme-toggle]");

    function getPreferredTheme() {
        try {
            const saved = window.localStorage.getItem(THEME_KEY);
            if (saved === "dark" || saved === "light") return saved;
        } catch {
            // Ignore storage restrictions
        }
        return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches
            ? "dark"
            : "light";
    }

    function applyTheme(theme) {
        const isDark = theme === "dark";
        root.setAttribute("data-bs-theme", isDark ? "dark" : "light");
        themeButtons.forEach((btn) => {
            btn.setAttribute("aria-pressed", String(isDark));
            btn.setAttribute("aria-label", isDark ? "Switch to light mode" : "Switch to dark mode");
            btn.setAttribute("title", isDark ? "Switch to light mode" : "Switch to dark mode");
            const icon = btn.querySelector("i");
            if (icon) {
                icon.classList.toggle("bi-sun-fill", isDark);
                icon.classList.toggle("bi-moon-stars-fill", !isDark);
            }
            const label = btn.querySelector("[data-theme-label]");
            if (label) {
                label.textContent = isDark ? "Light" : "Dark";
            }
        });
    }

    applyTheme(getPreferredTheme());
    themeButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            const next = root.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
            try {
                window.localStorage.setItem(THEME_KEY, next);
            } catch {
                // Ignore storage restrictions
            }
            applyTheme(next);
        });
    });

    // Update heading copy when switching Sign In / Create Account tabs
    const heading = document.getElementById("auth-heading");
    const subheading = document.getElementById("auth-subheading");
    const signinTab = document.getElementById("signin-tab");
    const registerTab = document.getElementById("register-tab");
    if (heading && subheading && signinTab && registerTab) {
        signinTab.addEventListener("shown.bs.tab", () => {
            heading.textContent = "Sign in to your workspace";
            subheading.textContent = "Enter your account credentials or create a new Level 1 account.";
        });
        registerTab.addEventListener("shown.bs.tab", () => {
            heading.textContent = "Create your L1 account";
            subheading.textContent = "Sign up for free Standard (L1) access to create and manage your own tasks.";
        });
    }

    // Mobile menu tab switching
    const mobileMenu = document.getElementById("mobileMenu");
    document.querySelectorAll(".mobile-tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            const targetTab = document.getElementById(btn.dataset.targetTab);
            if (targetTab && window.bootstrap) {
                window.bootstrap.Tab.getOrCreateInstance(targetTab).show();
            }
            if (mobileMenu && window.bootstrap) {
                window.bootstrap.Offcanvas.getOrCreateInstance(mobileMenu).hide();
            }
        });
    });

    // Reusable password visibility toggles
    document.querySelectorAll("[data-toggle-target]").forEach((toggle) => {
        toggle.addEventListener("click", () => {
            const input = document.getElementById(toggle.dataset.toggleTarget);
            if (!input) return;
            const show = input.type === "password";
            input.type = show ? "text" : "password";
            toggle.setAttribute("aria-pressed", String(show));
            toggle.setAttribute("aria-label", show ? "Hide password" : "Show password");
            const icon = toggle.querySelector("i");
            if (icon) {
                icon.classList.toggle("bi-eye", !show);
                icon.classList.toggle("bi-eye-slash", show);
            }
        });
    });

    // Live confirmation modal binding
    const confirmModal = document.getElementById("confirmModal");
    if (confirmModal) {
        confirmModal.addEventListener("show.bs.modal", (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            document.getElementById("confirmModalTitle").textContent =
                trigger.dataset.confirmTitle || "Confirm action";
            document.getElementById("confirmModalBody").textContent =
                trigger.dataset.confirmBody || "Are you sure?";
            document.getElementById("confirmModalCta").textContent =
                trigger.dataset.confirmCta || "Confirm";
            document.getElementById("confirmModalForm").action =
                trigger.dataset.confirmAction || "";
            const returnToInput = document.getElementById("confirmModalReturnTo");
            if (returnToInput) {
                returnToInput.value = trigger.dataset.confirmReturnTo || "";
            }
            const newLevelInput = document.getElementById("confirmModalNewLevel");
            if (newLevelInput) {
                newLevelInput.value = trigger.dataset.confirmNewLevel || "";
            }
        });
    }

    // Reset password modal binding (Superadmin)
    const resetModal = document.getElementById("resetPasswordModal");
    if (resetModal) {
        resetModal.addEventListener("show.bs.modal", (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            document.getElementById("resetPasswordUser").textContent =
                trigger.dataset.resetUser || "";
            document.getElementById("resetPasswordForm").action =
                trigger.dataset.resetAction || "";
            const pwInput = document.getElementById("modalNewPassword");
            if (pwInput) pwInput.value = "";
        });
    }

    // Live password match hint helper
    function wirePasswordMatch(pwId, confirmId, msgId) {
        const pw = document.getElementById(pwId);
        const confirm = document.getElementById(confirmId);
        const msg = document.getElementById(msgId);
        if (!pw || !confirm || !msg) return;
        const checkMatch = () => {
            if (!confirm.value) {
                msg.classList.add("d-none");
                return;
            }
            const match = pw.value === confirm.value;
            msg.classList.remove("d-none", "text-success", "text-danger");
            msg.classList.add(match ? "text-success" : "text-danger");
            msg.textContent = match ? "Passwords match." : "Passwords do not match yet.";
        };
        confirm.addEventListener("input", checkMatch);
        pw.addEventListener("input", checkMatch);
    }

    wirePasswordMatch("regPassword", "regConfirmPassword", "regPasswordMatchMsg");
    wirePasswordMatch("changeNewPassword", "changeConfirmPassword", "passwordMatchMsg");

    // Deadline mode & custom countdown controls (CSP-safe)
    document.querySelectorAll("[data-deadline-group]").forEach((group) => {
        const modeSelect = group.querySelector("[data-deadline-mode]");
        const presetSelect = group.querySelector("[data-deadline-preset]");
        const customInput = group.querySelector("[data-deadline-custom]");
        const exactInput = group.querySelector("[data-deadline-exact]");
        if (!modeSelect) return;

        const sync = () => {
            const mode = modeSelect.value;
            const showPreset = mode === "preset";
            const showExact = mode === "exact";
            const showCustom = showPreset && presetSelect && presetSelect.value === "custom";
            if (presetSelect) presetSelect.classList.toggle("d-none", !showPreset);
            if (customInput) customInput.classList.toggle("d-none", !showCustom);
            if (exactInput) exactInput.classList.toggle("d-none", !showExact);
        };

        modeSelect.addEventListener("change", sync);
        if (presetSelect) presetSelect.addEventListener("change", sync);
        sync();
    });

    // Enforce max-3 flare selection client-side (server also enforces)
    document.querySelectorAll("[data-flare-picker]").forEach((picker) => {
        const max = parseInt(picker.dataset.maxFlares || "3", 10);
        const checkboxes = Array.from(picker.querySelectorAll(".tm-flare-checkbox"));
        const counter = picker.querySelector("[data-flare-count]");

        const sync = () => {
            const checkedCount = checkboxes.filter((cb) => cb.checked).length;
            if (counter) counter.textContent = `(${checkedCount}/${max})`;
            checkboxes.forEach((cb) => {
                cb.disabled = !cb.checked && checkedCount >= max;
            });
        };

        checkboxes.forEach((cb) => cb.addEventListener("change", sync));
        sync();
    });

    // High-friction exact group name gate for safe group deletion (CSP-safe)
    document.querySelectorAll("[data-delete-group-form]").forEach((form) => {
        const expected = form.dataset.expectedName || "";
        const confirmInput = form.querySelector("[data-confirm-group-input]");
        const submitBtn = form.querySelector("[data-delete-group-submit]");
        const pendingRadios = Array.from(form.querySelectorAll("[data-pending-action]"));
        const targetSelect = form.querySelector("[data-target-group-select]");

        const syncSubmit = () => {
            if (submitBtn && confirmInput) {
                submitBtn.disabled = confirmInput.value.trim() !== expected;
            }
        };

        const syncMoveSelect = () => {
            if (!targetSelect) return;
            const moveRadio = pendingRadios.find((r) => r.value === "move");
            targetSelect.disabled = !(moveRadio && moveRadio.checked);
        };

        if (confirmInput) confirmInput.addEventListener("input", syncSubmit);
        pendingRadios.forEach((r) => r.addEventListener("change", syncMoveSelect));
        syncSubmit();
        syncMoveSelect();
    });

    // Edit Task Modal binding (CSP-safe)
    const editTaskModal = document.getElementById("editTaskModal");
    if (editTaskModal) {
        editTaskModal.addEventListener("show.bs.modal", (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const form = document.getElementById("editTaskForm");
            if (form) form.action = trigger.dataset.editAction || "";

            const textEl = document.getElementById("editTaskText");
            if (textEl) textEl.value = trigger.dataset.taskText || "";

            const returnToEl = document.getElementById("editTaskReturnTo");
            if (returnToEl) returnToEl.value = trigger.dataset.returnTo || "";

            const exactEl = document.getElementById("editDeadlineExact");
            if (exactEl) exactEl.value = trigger.dataset.dueValue || "";

            const modeEl = editTaskModal.querySelector("[data-deadline-mode]");
            if (modeEl) {
                modeEl.value = "keep";
                modeEl.dispatchEvent(new Event("change"));
            }

            const attached = (trigger.dataset.flareIds || "")
                .split(",")
                .filter(Boolean);
            editTaskModal.querySelectorAll("[data-edit-flare-cb]").forEach((cb) => {
                cb.checked = attached.includes(cb.value);
            });
            const firstCb = editTaskModal.querySelector("[data-edit-flare-cb]");
            if (firstCb) firstCb.dispatchEvent(new Event("change"));

            const isGroup = trigger.dataset.isGroup === "1";
            const publicWrap = document.getElementById("editTaskPublicWrap");
            const publicPresent = document.getElementById("editTaskIsPublicPresent");
            const publicToggle = document.getElementById("editTaskIsPublic");
            if (publicWrap) publicWrap.classList.toggle("d-none", !isGroup);
            if (publicPresent) publicPresent.value = isGroup ? "1" : "0";
            if (publicToggle) publicToggle.checked = trigger.dataset.isPublic === "1";

            const maxWorkersEl = document.getElementById("editMaxWorkers");
            if (maxWorkersEl) maxWorkersEl.value = trigger.dataset.maxWorkers || "1";
        });
    }

    // Review Task Completion Modal binding (CSP-safe)
    const reviewTaskModal = document.getElementById("reviewTaskModal");
    if (reviewTaskModal) {
        reviewTaskModal.addEventListener("show.bs.modal", (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const form = document.getElementById("reviewTaskForm");
            const rejectBtn = document.getElementById("reviewRejectBtn");
            const preview = document.getElementById("reviewTaskPreview");
            const returnToEl = document.getElementById("reviewTaskReturnTo");
            const noteInput = document.getElementById("reviewNoteInput");
            const freeWorkersCb = document.getElementById("reviewFreeWorkers");

            if (form) form.action = trigger.dataset.approveAction || "";
            if (rejectBtn) rejectBtn.setAttribute("formaction", trigger.dataset.rejectAction || "");
            if (preview) preview.textContent = trigger.dataset.taskText || "";
            if (returnToEl) returnToEl.value = trigger.dataset.returnTo || "";
            if (noteInput) noteInput.value = "";
            if (freeWorkersCb) freeWorkersCb.checked = false;
        });
    }

    // Edit User Role Flare Modal binding (CSP-safe)
    const editUserFlareModal = document.getElementById("editUserFlareModal");
    if (editUserFlareModal) {
        editUserFlareModal.addEventListener("show.bs.modal", (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const form = document.getElementById("editUserFlareForm");
            const userEl = document.getElementById("editUserFlareUsername");
            const labelEl = document.getElementById("editUserFlareLabel");
            const colorEl = document.getElementById("editUserFlareColor");
            const noteEl = document.getElementById("editUserFlareNote");
            const removeBtn = document.getElementById("editUserFlareRemoveBtn");

            if (form) form.action = trigger.dataset.flareAction || "";
            if (userEl) userEl.textContent = trigger.dataset.flareUser || "";
            if (labelEl) labelEl.value = trigger.dataset.flareLabel || "";
            if (colorEl) colorEl.value = trigger.dataset.flareColor || "indigo";
            if (noteEl) noteEl.value = "";
            if (removeBtn) {
                const hasFlare = trigger.dataset.flareHas === "1";
                removeBtn.classList.toggle("d-none", !hasFlare);
                removeBtn.setAttribute("formaction", trigger.dataset.flareRemoveAction || "");
            }
        });
    }
})();
