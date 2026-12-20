// Адрес backend
const API_BASE_URL = "http://127.0.0.1:8000";

// Универсальная функция запросов к API
async function apiRequest(path, options = {}) {
    const token = localStorage.getItem("access_token");

    const headers = {
        ...options.headers
    };

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    if (options.body && !(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(
        `${API_BASE_URL}${path}`,
        {
            ...options,
            headers
        }
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Ошибка обращения к серверу");
    }

    return data;
}


let canManageEvents = false;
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
const trainingTitle = document.getElementById("training-title");
const trainingDate = document.getElementById("training-date");
const trainingLocation = document.getElementById("training-location");
const trainingDescription = document.getElementById("training-description");
const trainingType = document.getElementById("training-type");

// ID тренировки, которую сейчас редактируем
let editingTrainingId = null;

// Открытие и закрытие формы создания тренировки
showTrainingFormButton.addEventListener("click", function() {
    trainingFormContainer.hidden = !trainingFormContainer.hidden;
});


// Авторизация пользователя
loginForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const email = document.getElementById("email").value;
    const password = document.getElementById("password").value;

    try {
        const data = await apiRequest("/users/login", {
            method: "POST",
            body: JSON.stringify({
                email: email,
                password: password
            })
        });

        localStorage.setItem("access_token", data.access_token);

        await loadUser();

    } catch (error) {
        message.textContent = error.message;
        message.style.color = "red";
    }
});


// Получение информации о пользователе
async function loadUser() {
    const user = await apiRequest("/users/me");

    // Заполняем личный кабинет
    userName.textContent = user.name;
    userEmail.textContent = user.email;
    userRole.textContent = user.role;

    canManageEvents = ["admin", "organizer"].includes(user.role);
    showTrainingFormButton.hidden = !canManageEvents;

    // Переключаем интерфейс
    authSection.hidden = true;
    dashboard.hidden = false;
    trainingsSection.hidden = false;

    await loadEvents();
}




// Создание события
trainingForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const eventData = {
        title: trainingTitle.value,
        event_type: trainingType.value,
        date: new Date(trainingDate.value).toISOString(),
        location: trainingLocation.value,
        description: trainingDescription.value
    };

    try {
        await apiRequest("/events/", {
            method: "POST",
            body: JSON.stringify(eventData)
        });

        trainingForm.reset();
        trainingFormContainer.hidden = true;

        await loadEvents();

        alert("Событие успешно создано!");

    } catch (error) {
        alert(error.message);
    }
});



// Выход из системы
logoutButton.addEventListener("click", function() {
    localStorage.removeItem("access_token");

    // Скрываем личный кабинет и тренировки
    dashboard.hidden = true;
    trainingsSection.hidden = true;
    authSection.hidden = false;

    // Очищаем список тренировок
    trainingsList.innerHTML = "";

    // Скрываем форму создания тренировки
    trainingFormContainer.hidden = true;
    trainingForm.reset();
    editingTrainingId = null;
    trainingForm.querySelector('button[type="submit"]').textContent = "Сохранить";

    // Сбрасываем форму авторизации
    loginForm.reset();
    message.textContent = "";
});



async function loadEvents() {
    const events = await apiRequest("/events/");

    trainingsList.innerHTML = "";

    events.forEach(function(event) {
        const eventElement = document.createElement("div");

        const title = document.createElement("h3");
        title.textContent = event.title;

        const type = document.createElement("p");
        type.textContent = event.event_type === "training"
            ? "Тип: Тренировка"
            : "Тип: Соревнование";

        const status = document.createElement("p");
        const statuses = {
            planned: "Запланировано",
            completed: "Завершено",
            cancelled: "Отменено"
        };
        status.textContent = `Статус: ${statuses[event.status] || event.status}`;

        const date = document.createElement("p");
        const formattedDate = new Date(event.date).toLocaleString("ru-RU", {
            day: "2-digit",
            month: "2-digit",
            year: "numeric",
            hour: "2-digit",
            minute: "2-digit"
        });
        date.textContent = `Дата: ${formattedDate}`;

        const location = document.createElement("p");
        location.textContent = `Место: ${event.location}`;

        const description = document.createElement("p");
        description.textContent = event.description || "Описание отсутствует";

        eventElement.append(
            title,
            type,
            status,
            date,
            location,
            description
        );

        trainingsList.appendChild(eventElement);
    });
}
