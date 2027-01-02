
const API_BASE_URL = "http://127.0.0.1:8000";

const loginForm = document.getElementById("login-form");
const message = document.getElementById("message");

loginForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const email = document.getElementById("email").value.trim();
    const password = document.getElementById("password").value;

    try {
        const response = await fetch(`${API_BASE_URL}/users/login`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                email: email,
                password: password
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Не удалось выполнить вход"
            );
        }

        localStorage.setItem("access_token", data.access_token);

        window.location.href = "index.html";

    } catch (error) {
        message.textContent = error.message;
        message.style.color = "#f87171";
    }
});
