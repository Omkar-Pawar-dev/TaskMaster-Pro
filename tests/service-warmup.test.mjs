import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const source = readFileSync(new URL("../app/static/js/service-warmup.js", import.meta.url), "utf8");

function createHarness(responses) {
    const status = {
        parts: [],
        classList: {
            add() {},
            remove() {}
        },
        replaceChildren(...parts) {
            this.parts = parts;
        },
        append(...parts) {
            this.parts.push(...parts);
        }
    };
    const button = { disabled: false };
    const form = {
        dataset: {},
        submitCount: 0,
        addEventListener(name, handler) {
            if (name === "submit") this.submitHandler = handler;
        },
        querySelectorAll() {
            return [button];
        },
        requestSubmit(submitter) {
            this.submitCount += 1;
            this.submitHandler({
                preventDefault() {
                    throw new Error("The resumed form submit must not be prevented.");
                },
                submitter
            });
        }
    };
    button.form = form;

    const fetch = async (url, options) => {
        assert.equal(url, "/healthz");
        assert.equal(options.cache, "no-store");
        return responses.shift();
    };
    const document = {
        getElementById() {
            return status;
        },
        querySelectorAll() {
            return [form];
        },
        createTextNode(value) {
            return value;
        },
        createElement() {
            return {
                addEventListener() {},
                className: "",
                textContent: "",
                type: ""
            };
        }
    };
    const window = {
        fetch,
        setTimeout(callback) {
            queueMicrotask(callback);
            return 1;
        },
        clearTimeout() {
        }
    };

    vm.runInNewContext(source, { AbortController, document, fetch, Promise, Date, window });
    return { button, form, status };
}

test("waits for a healthy database before submitting a form once", async () => {
    let clock = 0;
    const { button, form, status } = createHarness([
        { ok: false },
        { ok: true, json: async () => ({ status: "ok" }) }
    ]);
    const originalNow = Date.now;
    Date.now = () => {
        clock += 3000;
        return clock;
    };

    try {
        let prevented = false;
        await form.submitHandler({
            preventDefault() {
                prevented = true;
            },
            submitter: button
        });

        assert.equal(prevented, true);
        assert.equal(form.submitCount, 1);
        // Buttons stay disabled after /healthz resolves (no double-submit on slow connections).
        // They are re-enabled by the page reload (non-AJAX) or by ajax.js after fetch completes (AJAX).
        assert.equal(button.disabled, true);
        assert.ok(status.parts.join("").includes("free service may be waking"));
    } finally {
        Date.now = originalNow;
    }
});
