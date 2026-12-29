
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

    const response = await fetch(`${API_BASE_URL}${path}`, {
        ...options,
        headers
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.detail || "Ошибка обращения к серверу");
    }

    return data;
}


// Форматирование времени из сотых секунды в MM:SS:сотые
function formatTime(time, status) {
    if (status === "DSQ") {
        return "DSQ";
    }

    if (time === null || time === undefined) {
        return "—";
    }

    const minutes = Math.floor(time / 6000);
    const seconds = Math.floor((time % 6000) / 100);
    const hundredths = time % 100;

    return [
        String(minutes).padStart(2, "0"),
        String(seconds).padStart(2, "0"),
        String(hundredths).padStart(2, "0")
    ].join(":");
}


function renderResultsTable(participants) {
    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const tbody = document.createElement("tbody");

    const header = document.createElement("tr");

    const columns = [
        "№",
        "Участник",
        "Очки",
        "Попытка 1",
        "Штраф 1",
        "Попытка 2",
        "Штраф 2",
        "Лучшее время",
        "% от лидера"
    ];

    columns.forEach(function(column) {
        const th = document.createElement("th");
        th.textContent = column;
        header.appendChild(th);
    });

    thead.appendChild(header);
    table.append(thead, tbody);

    participants.forEach(function(participant) {
        const row = document.createElement("tr");

        const bothDsq =
            participant.attempt_1_status === "DSQ" &&
            participant.attempt_2_status === "DSQ";

        const values = [
            participant.place ?? "—",
            participant.start_number ?? "—",
            participant.points != null
                ? Math.round(participant.points)
                : "—",
            formatTime(
                participant.attempt_1_time,
                participant.attempt_1_status
            ),
            participant.attempt_1_penalty ?? "—",
            formatTime(
                participant.attempt_2_time,
                participant.attempt_2_status
            ),
            participant.attempt_2_penalty ?? "—",
            formatTime(
                participant.result_time,
                bothDsq ? "DSQ" : null
            ),
            participant.result_percent ?? "—"
        ];

        values.forEach(function(value) {
            const td = document.createElement("td");
            td.textContent = value;
            row.appendChild(td);
        });

        tbody.appendChild(row);
    });

    return table;
}



// Глобальные переменные
let canManageEvents = false;
let currentUser = null;
let editingEventId = null;


// Элементы авторизации
const loginForm = document.getElementById("login-form");
const message = document.getElementById("message");

const authSection = document.getElementById("auth-section");
const dashboard = document.getElementById("dashboard");

const userName = document.getElementById("user-name");
const userEmail = document.getElementById("user-email");
const userRole = document.getElementById("user-role");

const logoutButton = document.getElementById("logout-button");


// Элементы раздела событий
const trainingsSection = document.getElementById("trainings-section");
const trainingsList = document.getElementById("trainings-list");

const showTrainingFormButton =
    document.getElementById("show-training-form");

const trainingFormContainer =
    document.getElementById("training-form-container");

const trainingForm = document.getElementById("training-form");
const trainingTitle = document.getElementById("training-title");
const trainingDate = document.getElementById("training-date");
const trainingLocation = document.getElementById("training-location");
const trainingDescription =
    document.getElementById("training-description");

const trainingType = document.getElementById("training-type");

const trainingFormTitle =
    document.getElementById("training-form-title");

const saveEventButton =
    document.getElementById("save-event-button");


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

    userName.textContent = user.name;
    userEmail.textContent = user.email;
    userRole.textContent = user.role;

    canManageEvents = ["admin", "organizer"].includes(user.role);

    showTrainingFormButton.hidden = !canManageEvents;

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

    currentUser = null;
    canManageEvents = false;
    editingEventId = null;

    dashboard.hidden = true;
    trainingsSection.hidden = true;
    authSection.hidden = false;

    trainingsList.innerHTML = "";

    trainingFormContainer.hidden = true;
    trainingForm.reset();

    saveEventButton.textContent = "Создать событие";

    loginForm.reset();
    message.textContent = "";
});


// Загрузка и отображение событий
async function loadEvents() {
    try {
        const events = await apiRequest("/events/");

        trainingsList.innerHTML = "";

        events.forEach(function(event) {
            const eventElement = document.createElement("div");
            eventElement.classList.add("event-card");

            // Название
            const title = document.createElement("h3");
            title.textContent = event.title;

            // Тип события
            const type = document.createElement("p");
            type.classList.add("event-type");

            type.textContent = event.event_type === "training"
                ? "Тренировка"
                : "Соревнование";

            // Статус
            const status = document.createElement("span");
            status.classList.add(
                "event-status",
                `status-${event.status}`
            );

            const statuses = {
                planned: "Запланировано",
                completed: "Завершено",
                cancelled: "Отменено"
            };

            status.textContent =
                statuses[event.status] || event.status;

            // Дата
            const date = document.createElement("p");

            const formattedDate = new Date(event.date).toLocaleString(
                "ru-RU",
                {
                    day: "2-digit",
                    month: "2-digit",
                    year: "numeric",
                    hour: "2-digit",
                    minute: "2-digit"
                }
            );

            date.textContent = `Дата: ${formattedDate}`;

            // Место
            const location = document.createElement("p");
            location.textContent =
                `Место: ${event.location || "Не указано"}`;

            // Описание
            const description = document.createElement("p");
            description.classList.add("event-description");

            description.textContent =
                event.description || "Описание отсутствует";

            eventElement.append(
                title,
                type,
                status,
                date,
                location,
                description
            );


            // =====================================
            // УЧАСТНИКИ И РЕЗУЛЬТАТЫ
            // =====================================

            const resultsButton = document.createElement("button");
            resultsButton.textContent = "Участники и результаты";

            const resultsContainer = document.createElement("div");
            resultsContainer.classList.add("event-results");
            resultsContainer.hidden = true;

            resultsButton.addEventListener(
                "click",
                async function() {
                    resultsContainer.hidden =
                        !resultsContainer.hidden;

                    if (resultsContainer.hidden) {
                        return;
                    }

                    try {
                        const participants = await apiRequest(
                            `/events/${event.id}/participants/`
                        );

                        resultsContainer.innerHTML = "";

                        if (participants.length === 0) {
                            resultsContainer.textContent =
                                "Участников пока нет.";

                            return;
                        }

                        resultsContainer.appendChild(
                            renderResultsTable(participants)
                        );

                    } catch (error) {
                        resultsContainer.textContent = error.message;
                    }
                }
            );

            eventElement.append(resultsButton, resultsContainer);

            // =====================================
            // ИСТОРИЯ ВЕРСИЙ РЕЗУЛЬТАТОВ
            // =====================================

            if (
                currentUser &&
                (
                    currentUser.role === "admin" ||
                    (
                        currentUser.role === "organizer" &&
                        event.created_by === currentUser.id
                    )
                )
            ) {
                const versionsButton = document.createElement("button");
                versionsButton.textContent = "История импортов";

                const versionsContainer = document.createElement("div");
                versionsContainer.classList.add("event-versions");
                versionsContainer.hidden = true;

                const historicalResultsContainer = document.createElement("div");
                historicalResultsContainer.classList.add("historical-results");
                historicalResultsContainer.hidden = true;

                versionsButton.addEventListener(
                    "click",
                    async function() {
                        versionsContainer.hidden = !versionsContainer.hidden;

                        if (versionsContainer.hidden) {
                            historicalResultsContainer.hidden = true;
                            return;
                        }

                        try {
                            const versions = await apiRequest(
                                `/events/${event.id}/results/versions`
                            );

                            versionsContainer.innerHTML = "";

                            if (versions.length === 0) {
                                versionsContainer.textContent =
                                    "Импорты результатов ещё не выполнялись.";
                                return;
                            }

                            const title = document.createElement("h4");
                            title.textContent = "История загрузок";

                            const list = document.createElement("ul");

                            versions.forEach(function(version) {
                                const item = document.createElement("li");

                                const uploadedAt = new Date(
                                    version.uploaded_at
                                ).toLocaleString("ru-RU");

                                item.textContent =
                                    `Версия №${version.version} — ` +
                                    `${version.file_name} — ${uploadedAt}`;

                                item.style.cursor = "pointer";

                                item.addEventListener("click", async function() {
                                    try {
                                        const participants = await apiRequest(
                                            `/events/${event.id}/results/versions/${version.version}`
                                        );

                                        historicalResultsContainer.innerHTML = "";
                                        historicalResultsContainer.hidden = false;

                                        const historyTitle = document.createElement("h4");
                                        historyTitle.textContent =
                                            `Результаты версии №${version.version}`;

                                        historicalResultsContainer.appendChild(historyTitle);

                                        if (participants.length === 0) {
                                            historicalResultsContainer.append(
                                                "В этой версии нет результатов."
                                            );
                                            return;
                                        }

                                        historicalResultsContainer.appendChild(
                                            renderResultsTable(participants)
                                        );

                                    } catch (error) {
                                        historicalResultsContainer.textContent = error.message;
                                        historicalResultsContainer.hidden = false;
                                    }
                                });

                                list.appendChild(item);
                            });

                            versionsContainer.append(title, list);

                        } catch (error) {
                            versionsContainer.textContent = error.message;
                        }
                    }
                );

                eventElement.append(
                    versionsButton,
                    versionsContainer,
                    historicalResultsContainer
                );
            }


            // =====================================
            // УПРАВЛЕНИЕ СОБЫТИЕМ
            // =====================================

            const canManage =
                currentUser &&
                (
                    currentUser.role === "admin" ||
                    (
                        currentUser.role === "organizer" &&
                        event.created_by === currentUser.id
                    )
                );

            if (canManage) {
                const actions = document.createElement("div");
                actions.classList.add("event-actions");

                // Редактирование события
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
                    trainingDescription.value =
                        event.description || "";

                    trainingFormTitle.textContent =
                        "Редактирование события";

                    saveEventButton.textContent =
                        "Сохранить изменения";

                    trainingFormContainer.hidden = false;
                });

                actions.appendChild(editButton);


                // Импорт результатов Excel
                if (event.status !== "cancelled") {
                    const uploadButton =
                        document.createElement("button");

                    uploadButton.textContent =
                        "Загрузить результаты";

                    const fileInput =
                        document.createElement("input");

                    fileInput.type = "file";
                    fileInput.accept = ".xlsx";
                    fileInput.hidden = true;

                    uploadButton.addEventListener(
                        "click",
                        function() {
                            fileInput.click();
                        }
                    );

                    fileInput.addEventListener(
                        "change",
                        async function() {
                            const file = fileInput.files[0];

                            if (!file) {
                                return;
                            }

                            const formData = new FormData();
                            formData.append("file", file);

                            try {
                                const result = await apiRequest(
                                    `/events/${event.id}/results/import`,
                                    {
                                        method: "POST",
                                        body: formData
                                    }
                                );

                                alert(
                                    `Результаты загружены. ` +
                                    `Создана версия №${result.version}.`
                                );

                                await loadEvents();

                            } catch (error) {
                                alert(error.message);

                            } finally {
                                fileInput.value = "";
                            }
                        }
                    );

                    actions.append(uploadButton, fileInput);
                }


                // Отмена события
                if (event.status === "planned") {
                    const cancelButton =
                        document.createElement("button");

                    cancelButton.textContent = "Отменить событие";

                    cancelButton.addEventListener(
                        "click",
                        async function() {
                            const confirmed = confirm(
                                "Вы действительно хотите отменить это событие?"
                            );

                            if (!confirmed) {
                                return;
                            }

                            try {
                                await apiRequest(
                                    `/events/${event.id}/cancel`,
                                    {
                                        method: "POST"
                                    }
                                );

                                await loadEvents();

                                alert("Событие отменено.");

                            } catch (error) {
                                alert(error.message);
                            }
                        }
                    );

                    actions.appendChild(cancelButton);
                }

                eventElement.appendChild(actions);
            }

            trainingsList.appendChild(eventElement);
        });

    } catch (error) {
        alert(error.message);
    }
}


// Автоматическая проверка авторизации при открытии страницы
async function checkAuth() {
    const token = localStorage.getItem("access_token");

    if (!token) {
        return;
    }

    try {
        await loadUser();

    } catch (error) {
        localStorage.removeItem("access_token");

        dashboard.hidden = true;
        authSection.hidden = false;
    }
}

checkAuth();


// Переключение активного пункта бокового меню
const navLinks = document.querySelectorAll(".nav-link");

function updateActiveNav() {
    const currentHash = window.location.hash || "#trainings-section";

    navLinks.forEach(link => {
        link.classList.toggle(
            "active",
            link.getAttribute("href") === currentHash
        );
    });
}

window.addEventListener("hashchange", updateActiveNav);
updateActiveNav();