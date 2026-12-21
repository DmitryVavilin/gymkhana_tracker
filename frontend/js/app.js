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
let currentUser = null;
let editingEventId = null;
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
const trainingFormTitle = document.getElementById("training-form-title");
const saveEventButton = document.getElementById("save-event-button");

// ID тренировки, которую сейчас редактируем
let editingTrainingId = null;


// Открытие и закрытие формы создания события
showTrainingFormButton.addEventListener("click", function() {
    if (trainingFormContainer.hidden) {
        editingEventId = null;
        trainingForm.reset();

        trainingFormTitle.textContent = "Новое событие";
        saveEventButton.textContent = "Создать событие";

        trainingFormContainer.hidden = false;
    } else {
        trainingFormContainer.hidden = true;
    }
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
    currentUser = user;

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





// Создание и редактирование события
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
        if (editingEventId === null) {
            await apiRequest("/events/", {
                method: "POST",
                body: JSON.stringify(eventData)
            });

            alert("Событие успешно создано!");
        } else {
            await apiRequest(`/events/${editingEventId}`, {
                method: "PATCH",
                body: JSON.stringify(eventData)
            });

            alert("Событие успешно обновлено!");
        }

        trainingForm.reset();
        trainingFormContainer.hidden = true;
        editingEventId = null;

        await loadEvents();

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
        eventElement.classList.add("event-card");

        const title = document.createElement("h3");
        title.textContent = event.title;

        const type = document.createElement("p");
        type.classList.add("event-type");
        type.textContent = event.event_type === "training"
            ? "Тренировка"
            : "Соревнование";

        const status = document.createElement("span");
        status.classList.add("event-status", `status-${event.status}`);

        const statuses = {
            planned: "Запланировано",
            completed: "Завершено",
            cancelled: "Отменено"
        };

        status.textContent = statuses[event.status] || event.status;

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
        description.classList.add("event-description");
        description.textContent = event.description || "Описание отсутствует";

        eventElement.append(
            title,
            type,
            status,
            date,
            location,
            description
        );

        const canManage = currentUser && (
            currentUser.role === "admin"
            || (
                currentUser.role === "organizer"
                && event.created_by === currentUser.id
            )
        );

        if (canManage) {
            const actions = document.createElement("div");
            actions.classList.add("event-actions");

            const editButton = document.createElement("button");
            editButton.textContent = "Редактировать";
            editButton.addEventListener("click", function() {
                editingEventId = event.id;

                trainingTitle.value = event.title;
                trainingType.value = event.event_type;
                trainingDate.value = new Date(event.date)
                    .toISOString()
                    .slice(0, 16);
                trainingLocation.value = event.location;
                trainingDescription.value = event.description || "";

                trainingFormTitle.textContent = "Редактирование события";
                saveEventButton.textContent = "Сохранить изменения";

                trainingFormContainer.hidden = false;
            });

            actions.appendChild(editButton);

            if (event.status === "planned") {
                const cancelButton = document.createElement("button");
                cancelButton.textContent = "Отменить событие";

                cancelButton.addEventListener("click", async function() {
                    const confirmed = confirm(
                        "Вы действительно хотите отменить это событие?"
                    );

                    if (!confirmed) {
                        return;
                    }

                    try {
                        await apiRequest(`/events/${event.id}/cancel`, {
                            method: "POST"
                        });

                        await loadEvents();
                        alert("Событие отменено.");
                    } catch (error) {
                        alert(error.message);
                    }
                });

                actions.appendChild(cancelButton);
            }

            eventElement.appendChild(actions);
        }

        trainingsList.appendChild(eventElement);
    });
}
