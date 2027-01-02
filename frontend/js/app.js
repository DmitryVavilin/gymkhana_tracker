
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


function renderResultsTable(
    participants,
    editedAthleteIds = [],
    canEditResults = false,
    eventId = null
) {
    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const tbody = document.createElement("tbody");

    const columns = [
        "№",
        "Участник",
        "Очки",
        "Попытка 1",
        "Штраф 1",
        "Попытка 2",
        "Штраф 2",
        "Лучшее время",
        "% от лидера",
        "Изменения",
        ...(canEditResults ? ["Действия"] : [])
    ];

    const header = document.createElement("tr");

    columns.forEach(function(column) {
        const th = document.createElement("th");
        th.textContent = column;
        header.appendChild(th);
    });

    thead.appendChild(header);
    table.append(thead, tbody);

    // Настройки редактируемых столбцов
    const fields = [
        { key: "place", type: "number" },
        { key: "start_number", type: "text" },
        { key: "points", type: "number" },
        { key: "attempt_1_time", type: "time" },
        { key: "attempt_1_penalty", type: "number" },
        { key: "attempt_2_time", type: "time" },
        { key: "attempt_2_penalty", type: "number" },
        { key: "result_time", type: "time" },
        { key: "result_percent", type: "number" }
    ];

    participants.forEach(function(participant) {
        const row = document.createElement("tr");

        const wasEdited = editedAthleteIds.includes(
            participant.athlete_profile_id
        );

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

        // Создаём обычные ячейки
        values.forEach(function(value) {
            const td = document.createElement("td");
            td.textContent = value;
            row.appendChild(td);
        });

        // Ячейка с отметкой об изменениях
        const editedCell = document.createElement("td");

        if (wasEdited) {
            const editedLabel = document.createElement("span");
            editedLabel.textContent = "Изменён";
            editedLabel.classList.add("edited-label");

            editedCell.appendChild(editedLabel);
        }

        row.appendChild(editedCell);

        // Если редактирование недоступно — заканчиваем строку
        if (!canEditResults) {
            tbody.appendChild(row);
            return;
        }

        const editCell = document.createElement("td");
        const editButton = document.createElement("button");

        editButton.textContent = "Исправить";
        editCell.appendChild(editButton);
        row.appendChild(editCell);

        tbody.appendChild(row);

        // Режим редактирования
        editButton.addEventListener("click", function() {
            if (editButton.textContent === "Исправить") {
                fields.forEach(function(field, index) {
                    const input = document.createElement("input");

                    input.type = "text";

                    if (field.type === "number") {
                        input.inputMode = "decimal";
                    }

                    if (field.key === "points" ||
                        field.key === "result_percent") {
                        input.step = "any";
                    }

                    if (field.type === "time") {
                        input.placeholder = "MM:SS:сотые";
                        input.value = field.key === "attempt_1_time"
                            ? formatTime(
                                participant.attempt_1_time,
                                participant.attempt_1_status
                            )
                            : field.key === "attempt_2_time"
                                ? formatTime(
                                    participant.attempt_2_time,
                                    participant.attempt_2_status
                                )
                                : formatTime(
                                    participant.result_time,
                                    bothDsq ? "DSQ" : null
                                );
                    } else {
                        input.value = participant[field.key] != null
                            ? String(participant[field.key])
                            : "";
                    }

                    row.children[index].textContent = "";
                    row.children[index].appendChild(input);
                });

                editButton.textContent = "Сохранить";

                const cancelButton = document.createElement("button");
                cancelButton.textContent = "Отмена";

                editCell.appendChild(cancelButton);

                cancelButton.addEventListener("click", function() {
                    values.forEach(function(value, index) {
                        row.children[index].textContent = value;
                    });

                    editCell.innerHTML = "";
                    editButton.textContent = "Исправить";
                    editCell.appendChild(editButton);
                });

                return;
            }

            // Сохранение изменений
            async function saveCorrections() {
                const corrections = {};

                function parseTime(value) {
                    const normalized = value.trim();

                    if (normalized.toUpperCase() === "DSQ") {
                        return null;
                    }

                    const match = normalized.match(
                        /^(\d{1,2}):(\d{2}):(\d{2})$/
                    );

                    if (!match) {
                        throw new Error(
                            "Время должно быть в формате MM:SS:сотые"
                        );
                    }

                    const minutes = Number(match[1]);
                    const seconds = Number(match[2]);
                    const hundredths = Number(match[3]);

                    if (seconds > 59 || hundredths > 99) {
                        throw new Error("Некорректное значение времени");
                    }

                    return minutes * 6000 +
                        seconds * 100 +
                        hundredths;
                }

                try {
                    fields.forEach(function(field, index) {
                        const input = row.children[index].querySelector("input");
                        const value = input.value.trim();

                        let parsedValue;

                        if (field.type === "time") {
                            parsedValue = parseTime(value);
                        } else if (field.key === "start_number") {
                            parsedValue = value || null;
                        } else {
                            parsedValue = value === ""
                                ? null
                                : Number(value);

                            if (
                                parsedValue !== null &&
                                !Number.isFinite(parsedValue)
                            ) {
                                throw new Error(
                                    "Проверь числовые значения"
                                );
                            }
                        }

                        const originalValue = participant[field.key] ?? null;

                        if (field.key === "attempt_1_time") {
                            if (value.toUpperCase() === "DSQ") {
                                corrections.attempt_1_status = "DSQ";
                                corrections.attempt_1_time = null;
                            } else {
                                corrections.attempt_1_status = "OK";
                                corrections.attempt_1_time = parsedValue;
                            }
                        } else if (field.key === "attempt_2_time") {
                            if (value.toUpperCase() === "DSQ") {
                                corrections.attempt_2_status = "DSQ";
                                corrections.attempt_2_time = null;
                            } else {
                                corrections.attempt_2_status = "OK";
                                corrections.attempt_2_time = parsedValue;
                            }
                        } else if (
                            parsedValue !== originalValue &&
                            !(parsedValue === null && originalValue === null)
                        ) {
                            corrections[field.key] = parsedValue;
                        }
                    });

                    // Убираем статусы, если соответствующее время не менялось
                    if (
                        corrections.attempt_1_time === undefined
                    ) {
                        delete corrections.attempt_1_status;
                    }

                    if (
                        corrections.attempt_2_time === undefined
                    ) {
                        delete corrections.attempt_2_status;
                    }

                    if (Object.keys(corrections).length === 0) {
                        alert("Изменений нет.");
                        return;
                    }

                    await apiRequest(
                        `/events/${eventId}/results/${participant.athlete_profile_id}`,
                        {
                            method: "PATCH",
                            body: JSON.stringify(corrections)
                        }
                    );

                    // Загружаем обновлённые результаты
                    const updatedParticipants = await apiRequest(
                        `/events/${eventId}/participants/`
                    );

                    const updatedEditedAthleteIds = await apiRequest(
                        `/events/${eventId}/results/edited-athletes`
                    );

                    const updatedTable = renderResultsTable(
                        updatedParticipants,
                        updatedEditedAthleteIds,
                        canEditResults,
                        eventId
                    );

                    table.replaceWith(updatedTable);

                } catch (error) {
                    alert(error.message);
                }
            }

            saveCorrections();
        });
    });

    return table;
}



// Глобальные переменные
let canManageEvents = false;
let currentUser = null;
let editingEventId = null;


// Элементы личного кабинета
const dashboard = document.getElementById("dashboard");
const profileSection = document.getElementById("profile-section");
const profileNavLink = document.getElementById("profile-nav-link");

const userName = document.getElementById("user-name");
const userEmail = document.getElementById("user-email");
const userRole = document.getElementById("user-role");

const logoutButton = document.getElementById("logout-button");


// Элементы раздела событий
const trainingsSection = document.getElementById("trainings-section");
const trainingsList = document.getElementById("trainings-list");


// Элементы календаря
const calendarYearsView = document.getElementById("calendar-years-view");
const calendarYears = document.getElementById("calendar-years");

const calendarMonthsView = document.getElementById("calendar-months-view");
const calendarMonths = document.getElementById("calendar-months");
const calendarSelectedYear = document.getElementById("calendar-selected-year");

const calendarMonthView = document.getElementById("calendar-month-view");
const calendarGrid = document.getElementById("calendar-grid");
const calendarMonthLabel = document.getElementById("calendar-month-label");
const selectedDateTitle = document.getElementById("selected-date-title");

const backToYearsButton = document.getElementById("back-to-years");
const backToMonthsButton = document.getElementById("back-to-months");


// Отображение годов, в которых есть события
function renderCalendarYears() {
    calendarYears.innerHTML = "";

    const years = [
        ...new Set(
            allEvents.map(event => new Date(event.date).getFullYear())
        )
    ].sort((a, b) => b - a);

    if (years.length === 0) {
        calendarYears.textContent = "Событий пока нет.";
        return;
    }

    years.forEach(year => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "calendar-year-button";
        button.textContent = year;

        button.addEventListener("click", () => {
            selectedYear = year;
            calendarSelectedYear.textContent = year;

            calendarYearsView.hidden = true;
            calendarMonthsView.hidden = false;

            renderCalendarMonths();
        });

        calendarYears.appendChild(button);
    });
}


// Отображение месяцев, в которых есть события
function renderCalendarMonths() {
    calendarMonths.innerHTML = "";

    const months = [
        ...new Set(
            allEvents
                .filter(event =>
                    new Date(event.date).getFullYear() === selectedYear
                )
                .map(event => new Date(event.date).getMonth())
        )
    ].sort((a, b) => a - b);

    const monthFormatter = new Intl.DateTimeFormat("ru-RU", {
        month: "long"
    });

    months.forEach(monthNumber => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "calendar-month-button";

        const monthName = monthFormatter.format(
            new Date(selectedYear, monthNumber, 1)
        );

        button.textContent =
            monthName.charAt(0).toUpperCase() + monthName.slice(1);

        button.addEventListener("click", () => {
            selectedMonth = monthNumber;
            selectedDate = null;

            calendarMonthsView.hidden = true;
            calendarMonthView.hidden = false;

            calendarMonthLabel.textContent =
                `${button.textContent} ${selectedYear}`;

            selectedDateTitle.textContent = "Выберите дату";
            trainingsList.innerHTML = "";

            renderCalendarMonth();
        });

        calendarMonths.appendChild(button);
    });
}


function renderCalendarMonth() {
    calendarGrid.innerHTML = "";

    // Первый день месяца
    const firstDay = new Date(selectedYear, selectedMonth, 1);

    // Количество дней в месяце
    const daysInMonth = new Date(
        selectedYear,
        selectedMonth + 1,
        0
    ).getDate();

    // Смещение: понедельник = 0, воскресенье = 6
    const startOffset = (firstDay.getDay() + 6) % 7;

    // Количество ячеек календаря (4, 5 или 6 недель)
    const totalCells = Math.ceil(
        (startOffset + daysInMonth) / 7
    ) * 7;

    // Даты, на которые приходятся события
    const eventDates = new Set(
        allEvents
            .filter(event => {
                const date = new Date(event.date);

                return (
                    date.getFullYear() === selectedYear &&
                    date.getMonth() === selectedMonth
                );
            })
            .map(event => getDateKey(new Date(event.date)))
    );

    for (let i = 0; i < totalCells; i++) {
        const day = i - startOffset + 1;

        // Пустые ячейки перед первым и после последнего дня
        if (day < 1 || day > daysInMonth) {
            const emptyCell = document.createElement("div");
            emptyCell.className = "calendar-empty-day";
            calendarGrid.appendChild(emptyCell);
            continue;
        }

        const date = new Date(selectedYear, selectedMonth, day);
        const dateKey = getDateKey(date);

        const button = document.createElement("button");
        button.type = "button";
        button.className = "calendar-day-button";
        button.textContent = day;

        button.setAttribute("aria-label", date.toLocaleDateString("ru-RU"));

        // Отмечаем даты с событиями
        if (eventDates.has(dateKey)) {
            button.classList.add("has-events");

            const marker = document.createElement("span");
            marker.className = "calendar-event-marker";
            button.appendChild(marker);
        }

        // Выделяем выбранную дату
        if (selectedDate && getDateKey(selectedDate) === dateKey) {
            button.classList.add("selected");
        }

        // Выбор даты
        button.addEventListener("click", () => {
            selectedDate = date;

            renderCalendarMonth();
            loadEvents(false);
        });

        calendarGrid.appendChild(button);
    }
}


// Состояние календаря
let allEvents = [];
let selectedYear = null;
let selectedMonth = null;
let selectedDate = null;

// Формат даты для сравнения событий
function getDateKey(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
}

// Возврат к выбору годов
backToYearsButton.addEventListener("click", function() {
    calendarMonthsView.hidden = true;
    calendarYearsView.hidden = false;
});

// Возврат к выбору месяцев
backToMonthsButton.addEventListener("click", function() {
    calendarMonthView.hidden = true;
    calendarMonthsView.hidden = false;
});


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





// Получение информации о пользователе
async function loadUser() {
    const user = await apiRequest("/users/me");

    currentUser = user;
    profileNavLink.hidden = false;

    userName.textContent = user.name;
    userEmail.textContent = user.email;
    userRole.textContent = user.role;

    canManageEvents = ["admin", "organizer"].includes(user.role);

    showTrainingFormButton.hidden = !canManageEvents;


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
    profileNavLink.hidden = true;
    canManageEvents = false;
    editingEventId = null;

    showTrainingFormButton.hidden = true;

    trainingsList.innerHTML = "";

    trainingFormContainer.hidden = true;
    trainingForm.reset();

    saveEventButton.textContent = "Создать событие";


    loadEvents();
});


// Загрузка и отображение событий
async function loadEvents(refresh = true) {
    try {
        if (refresh) {
            allEvents = await apiRequest("/events/");
            renderCalendarYears();
        }


        const dateKey = selectedDate
            ? getDateKey(selectedDate)
            : null;

        if (selectedDate) {
            selectedDateTitle.textContent = selectedDate.toLocaleDateString(
                "ru-RU",
                {
                    day: "numeric",
                    month: "long",
                    year: "numeric"
                }
            );
        } else {
            selectedDateTitle.textContent = "Выберите дату";
        }

        const selectedEvents = allEvents.filter(
            event => getDateKey(new Date(event.date)) === dateKey
        );

        trainingsList.innerHTML = "";

        if (!selectedDate) {
            return;
        }

        if (selectedEvents.length === 0) {
            trainingsList.textContent = "На эту дату событий нет.";
            return;
        }


        selectedEvents.forEach(function(event) {
            const eventElement = document.createElement("div");
            eventElement.classList.add("event-card");

            const closeButton = document.createElement("button");
            closeButton.textContent = "×";
            closeButton.classList.add("event-card-close");
            closeButton.type = "button";

            closeButton.addEventListener("click", () => {
                selectedDate = null;
                trainingsList.innerHTML = "";
                selectedDateTitle.textContent = "Выберите дату";
                renderCalendarMonth();
            });

            eventElement.appendChild(closeButton);

            // Проверяем, может ли пользователь редактировать результаты
            const canEditResults =
                currentUser &&
                (
                    currentUser.role === "admin" ||
                    (
                        currentUser.role === "organizer" &&
                        event.created_by === currentUser.id
                    )
                );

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

                        let editedAthleteIds = [];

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
                            editedAthleteIds = await apiRequest(
                                `/events/${event.id}/results/edited-athletes`
                            );
                        }

                        resultsContainer.innerHTML = "";

                        if (participants.length === 0) {
                            resultsContainer.textContent =
                                "Участников пока нет.";

                            return;
                        }

                        resultsContainer.appendChild(
                            renderResultsTable(
                                participants,
                                editedAthleteIds,
                                canEditResults,
                                event.id
                            )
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
        profileNavLink.hidden = true;
        await loadEvents();
        return;
    }

    try {
        await loadUser();

    } catch (error) {
        localStorage.removeItem("access_token");

        currentUser = null;
        canManageEvents = false;

        showTrainingFormButton.hidden = true;

        await loadEvents();
    }
}

checkAuth();


// Переключение разделов через боковое меню
const navLinks = document.querySelectorAll(".nav-link");

function navigateToSection() {
    const currentHash = window.location.hash || "#dashboard";

    // Скрываем все разделы
    dashboard.hidden = true;
    trainingsSection.hidden = true;
    profileSection.hidden = true;

    // Показываем выбранный раздел
    const activeSection = document.querySelector(currentHash);

    if (activeSection) {
        activeSection.hidden = false;
    }

    // Подсвечиваем активный пункт меню
    navLinks.forEach(link => {
        link.classList.toggle(
            "active",
            link.getAttribute("href") === currentHash
        );
    });
}

window.addEventListener("hashchange", navigateToSection);

navigateToSection();