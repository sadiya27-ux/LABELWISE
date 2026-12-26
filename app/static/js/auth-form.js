// Client-side feedback supplements, but does not replace, the server validators.
(function () {
    "use strict";

    function validationMessage(name, raw, values, mode) {
        const value = name === "name" || name === "email" ? raw.trim() : raw;
        if (name === "name") {
            if (!value) return "Please enter your name.";
            if (value.length < 2 || value.length > 100) return "Enter a name between 2 and 100 characters.";
        } else if (name === "email") {
            if (!value) return "Please enter your email.";
            if (value.length > 150) return "Email must be 150 characters or fewer.";
            if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/u.test(value))
                return "Enter a valid email address, for example name@example.com.";
        } else if (name === "password") {
            if (!value.trim()) return mode === "register" ? "Please enter a password." : "Please enter your password.";
            if (mode === "register") {
                if (value.length < 8 || value.length > 128) return "Password must be between 8 and 128 characters.";
                if (!/[A-Z]/.test(value) || !/[a-z]/.test(value) || !/[0-9]/.test(value) || !/[^A-Za-z0-9]/.test(value))
                    return "Password must contain at least 8 characters, one uppercase letter, one lowercase letter, one number, and one special character.";
            } else if (value.length > 128) return "Password must be 128 characters or fewer.";
        } else if (name === "confirm_password") {
            if (!value.trim()) return "Please confirm your password.";
            if (value !== values.password) return "Passwords do not match.";
        }
        return "";
    }

    if (typeof module !== "undefined" && module.exports) module.exports = { validationMessage };
    if (typeof document === "undefined") return;

    const form = document.querySelector("form[data-auth-form]");
    if (!form) return;
    const mode = form.dataset.authForm;
    const fields = Array.from(form.querySelectorAll("input[name]"))
        .filter(field => ["name", "email", "password", "confirm_password"].includes(field.name));
    const find = name => fields.find(field => field.name === name);
    const values = () => Object.fromEntries(fields.map(field => [field.name, field.value]));

    function show(field, message) {
        const id = field.name + "-errors";
        let box = document.getElementById(id);
        if (!box && message) {
            box = document.createElement("div");
            box.id = id;
            box.className = "field-errors";
            box.setAttribute("role", "alert");
            field.closest(".form-group").append(box);
        }
        if (box) {
            box.textContent = "";
            box.hidden = !message;
            if (message) {
                const error = document.createElement("span");
                error.className = "error";
                error.textContent = message;
                box.append(error);
            }
        }
        const descriptions = (field.getAttribute("aria-describedby") || "").split(/\s+/).filter(x => x && x !== id);
        if (message) descriptions.push(id);
        if (descriptions.length) field.setAttribute("aria-describedby", descriptions.join(" "));
        else field.removeAttribute("aria-describedby");
        field.setAttribute("aria-invalid", String(Boolean(message)));
    }

    function validate(field) {
        const message = validationMessage(field.name, field.value, values(), mode);
        show(field, message);
        return !message;
    }

    form.addEventListener("submit", event => {
        const invalid = fields.filter(field => !validate(field));
        if (invalid.length) {
            event.preventDefault();
            invalid[0].focus();
        }
    });

    for (const field of fields) {
        field.addEventListener("blur", () => {
            if (field.value || field.getAttribute("aria-invalid") === "true") validate(field);
        });
        field.addEventListener("input", () => {
            if (field.getAttribute("aria-invalid") === "true") validate(field);
            // A changed password may make a previously entered confirmation invalid.
            if (field.name === "password") {
                const confirm = find("confirm_password");
                if (confirm && (confirm.value || confirm.getAttribute("aria-invalid") === "true")) validate(confirm);
            }
        });
    }
})();
