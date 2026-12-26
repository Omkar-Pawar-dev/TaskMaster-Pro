(() => {
    const app = document.getElementById("chatApp");
    if (!app) return;

    const currentUserId = Number(app.dataset.userId || 0);
    const currentRole = Number(app.dataset.roleLevel || 0);
    const activeRoom = app.dataset.activeRoom || "general";
    const activePeerId = app.dataset.peerId ? Number(app.dataset.peerId) : null;
    const csrfToken = app.dataset.csrfToken || "";

    const messagesEl = document.getElementById("messagesList");
    const emptyState = document.getElementById("chatEmptyState");
    const typingEl = document.getElementById("typingIndicator");
    const statusDot = document.getElementById("socketStatusDot");
    const statusText = document.getElementById("socketStatusText");
    const composerForm = document.getElementById("composerForm");
    const composerInput = document.getElementById("composerInput");

    const editModalEl = document.getElementById("editMessageModal");
    const editForm = document.getElementById("editMessageForm");
    const editInput = document.getElementById("editMessageInput");

    const deleteModalEl = document.getElementById("deleteMessageModal");
    const deleteForm = document.getElementById("deleteMessageForm");

    function scrollToBottom() {
        if (messagesEl) {
            messagesEl.scrollTop = messagesEl.scrollHeight;
        }
    }

    function canManage(msg) {
        if (currentRole >= 2 && !msg.recipient_id) return true;
        return currentRole >= 1 && Number(msg.sender_id) === currentUserId;
    }

    function buildBubbleRow(msg) {
        const isMine = currentUserId > 0 && Number(msg.sender_id) === currentUserId;
        const row = document.createElement("div");
        row.className = `wa-bubble-row ${isMine ? "is-mine" : "is-theirs"}`;
        row.dataset.messageId = String(msg.id);

        const bubble = document.createElement("div");
        bubble.className = "wa-bubble";

        if (!isMine && !activePeerId) {
            const sender = document.createElement("div");
            sender.className = "wa-bubble-sender";
            sender.textContent = `@${msg.sender_username}`;
            bubble.appendChild(sender);
        }

        const text = document.createElement("div");
        text.className = "wa-bubble-text";
        text.textContent = msg.body;
        bubble.appendChild(text);

        const footer = document.createElement("div");
        footer.className = "wa-bubble-footer";

        if (msg.edited) {
            const edited = document.createElement("span");
            edited.className = "wa-edited-tag";
            edited.textContent = "edited";
            footer.appendChild(edited);
        }

        const time = document.createElement("span");
        time.textContent = msg.created_at;
        footer.appendChild(time);

        if (canManage(msg)) {
            const actions = document.createElement("span");
            actions.className = "wa-bubble-actions";

            const editBtn = document.createElement("button");
            editBtn.type = "button";
            editBtn.className = "wa-action-btn";
            editBtn.setAttribute("aria-label", "Edit message");
            editBtn.innerHTML = '<i class="bi bi-pencil" aria-hidden="true"></i>';
            editBtn.dataset.bsToggle = "modal";
            editBtn.dataset.bsTarget = "#editMessageModal";
            editBtn.dataset.messageId = String(msg.id);
            editBtn.dataset.messageBody = msg.body;

            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.className = "wa-action-btn is-danger";
            delBtn.setAttribute("aria-label", "Delete message");
            delBtn.innerHTML = '<i class="bi bi-trash3" aria-hidden="true"></i>';
            delBtn.dataset.bsToggle = "modal";
            delBtn.dataset.bsTarget = "#deleteMessageModal";
            delBtn.dataset.messageId = String(msg.id);

            actions.append(editBtn, delBtn);
            footer.appendChild(actions);
        }

        bubble.appendChild(footer);
        row.appendChild(bubble);
        return row;
    }

    function appendMessage(msg) {
        if (!messagesEl || msg.room !== activeRoom) return;
        if (messagesEl.querySelector(`[data-message-id="${msg.id}"]`)) return;
        if (emptyState) emptyState.classList.add("d-none");
        messagesEl.appendChild(buildBubbleRow(msg));
        scrollToBottom();
    }

    function updateMessage(msg) {
        if (!messagesEl || msg.room !== activeRoom) return;
        const row = messagesEl.querySelector(`[data-message-id="${msg.id}"]`);
        if (!row) return;
        const replacement = buildBubbleRow(msg);
        row.replaceWith(replacement);
    }

    function deleteMessage(id) {
        if (!messagesEl) return;
        const row = messagesEl.querySelector(`[data-message-id="${id}"]`);
        if (row) row.remove();
        if (!messagesEl.querySelector(".wa-bubble-row") && emptyState) {
            emptyState.classList.remove("d-none");
        }
    }

    // Bind edit modal
    if (editModalEl && editForm && editInput) {
        editModalEl.addEventListener("show.bs.modal", (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const id = trigger.dataset.messageId;
            const row = messagesEl?.querySelector(`[data-message-id="${id}"]`);
            const currentText =
                row?.querySelector(".wa-bubble-text")?.textContent ||
                trigger.dataset.messageBody ||
                "";
            editForm.action = `/messages/${id}/edit`;
            editForm.dataset.messageId = id;
            editInput.value = currentText;
            window.setTimeout(() => editInput.focus(), 100);
        });
    }

    // Bind delete modal
    if (deleteModalEl && deleteForm) {
        deleteModalEl.addEventListener("show.bs.modal", (event) => {
            const trigger = event.relatedTarget;
            if (!trigger) return;
            const id = trigger.dataset.messageId;
            deleteForm.action = `/messages/${id}/delete`;
            deleteForm.dataset.messageId = id;
        });
    }

    // Send message via fetch (instant UX; falls back to normal POST if JS fails)
    if (composerForm && composerInput) {
        composerForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const body = composerInput.value.trim();
            if (!body) return;
            composerInput.disabled = true;
            try {
                const res = await fetch("/messages", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        Accept: "application/json",
                        "X-CSRFToken": csrfToken,
                    },
                    body: JSON.stringify({
                        body,
                        recipient_id: activePeerId,
                    }),
                });
                if (!res.ok) {
                    const err = await res.json().catch(() => ({}));
                    alert(err.error || "Could not send message.");
                    return;
                }
                const data = await res.json();
                composerInput.value = "";
                appendMessage(data.message);
                if (socket?.connected) {
                    socket.emit("typing", { peer_id: activePeerId, is_typing: false });
                }
            } finally {
                composerInput.disabled = false;
                composerInput.focus();
            }
        });
    }

    // Edit message via fetch
    if (editForm && editInput) {
        editForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const id = editForm.dataset.messageId;
            const body = editInput.value.trim();
            if (!id || !body) return;
            const res = await fetch(`/messages/${id}/edit`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    Accept: "application/json",
                    "X-CSRFToken": csrfToken,
                },
                body: JSON.stringify({ body }),
            });
            if (res.ok) {
                const data = await res.json();
                updateMessage(data.message);
                window.bootstrap?.Modal.getInstance(editModalEl)?.hide();
            }
        });
    }

    // Delete message via fetch
    if (deleteForm) {
        deleteForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const id = deleteForm.dataset.messageId;
            if (!id) return;
            const res = await fetch(`/messages/${id}/delete`, {
                method: "POST",
                headers: {
                    Accept: "application/json",
                    "X-CSRFToken": csrfToken,
                },
            });
            if (res.ok) {
                deleteMessage(id);
                window.bootstrap?.Modal.getInstance(deleteModalEl)?.hide();
            }
        });
    }

    // Connect Socket.IO for live updates
    let socket = null;
    let typingTimer = null;
    if (typeof window.io === "function") {
        socket = window.io({ transports: ["websocket", "polling"] });

        const joinRoom = () => {
            if (activePeerId) {
                socket.emit("join_dm", { peer_id: activePeerId });
            } else {
                socket.emit("join_general");
            }
        };

        socket.on("connect", () => {
            statusDot?.classList.add("is-online");
            if (statusText) statusText.textContent = "Live";
            joinRoom();
        });

        socket.on("disconnect", () => {
            statusDot?.classList.remove("is-online");
            if (statusText) statusText.textContent = "Reconnecting…";
        });

        socket.on("message:new", (msg) => appendMessage(msg));
        socket.on("message:updated", (msg) => updateMessage(msg));
        socket.on("message:deleted", (payload) => {
            if (payload?.room === activeRoom) deleteMessage(payload.id);
        });

        let hideTypingTimer = null;
        socket.on("typing", (payload) => {
            if (!typingEl || payload?.room !== activeRoom) return;
            window.clearTimeout(hideTypingTimer);
            if (payload.is_typing) {
                typingEl.textContent = `@${payload.username} is typing…`;
                hideTypingTimer = window.setTimeout(() => {
                    typingEl.textContent = "";
                }, 3000);
            } else {
                typingEl.textContent = "";
            }
        });

        if (composerInput) {
            composerInput.addEventListener("input", () => {
                if (!socket?.connected) return;
                socket.emit("typing", { peer_id: activePeerId, is_typing: true });
                window.clearTimeout(typingTimer);
                typingTimer = window.setTimeout(() => {
                    socket.emit("typing", { peer_id: activePeerId, is_typing: false });
                }, 1500);
            });
        }
    }

    scrollToBottom();
})();
