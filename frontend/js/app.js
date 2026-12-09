
const loginForm = document.getElementById("login-form");
const message = document.getElementById("message");

const authSection = document.getElementById("auth-section");
const dashboard = document.getElementById("dashboard");

const userName = document.getElementById("user-name");
const userEmail = document.getElementById("user-email");
const userRole = document.getElementById("user-role");

const logoutButton = document.getElementById("logout-button");


// Элементы раздела тренировок
const trainingsSection = document.getElementById("trainings-section");
const trainingsList = document.getElementById("trainings-list");

const showTrainingFormButton = document.getElementById("show-training-form");
const trainingFormContainer = document.getElementById("training-form-container");
const trainingForm = document.getElementById("training-form");


// Авторизация пользователя
loginForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    try {
        const response = await fetch("http://127.0.0.1:8000/users/login", {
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
            throw new Error(data.detail || "Ошибка авторизации");
        }

        // Сохраняем токен
        localStorage.setItem("access_token", data.access_token);

        // Получаем данные пользователя
        await loadUser();

    } catch (error) {
        message.textContent = error.message;
        message.style.color = "red";
    }
});


// Получение информации о пользователе
async function loadUser() {
    const token = localStorage.getItem("access_token");

    const response = await fetch("http://127.0.0.1:8000/users/me", {
        headers: {
            "Authorization": `Bearer ${token}`
        }
    });

    const user = await response.json();

    if (!response.ok) {
        throw new Error(user.detail || "Не удалось получить пользователя");
    }

    // Заполняем личный кабинет
    userName.textContent = user.name;
    userEmail.textContent = user.email;
    userRole.textContent = user.role;

    // Переключаем интерфейс
    authSection.hidden = true;
    dashboard.hidden = false;
}


// Выход из системы
logoutButton.addEventListener("click", function() {
    localStorage.removeItem("access_token");

    dashboard.hidden = true;
    authSection.hidden = false;

    loginForm.reset();
    message.textContent = "";
});
