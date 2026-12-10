let isAdmin = false;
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


    // Проверяем, является ли пользователь администратором
   isAdmin = user.role === "admin";

    // Показываем кнопку создания только администратору
    showTrainingFormButton.hidden = !isAdmin;

    // Переключаем интерфейс
    authSection.hidden = true;
    dashboard.hidden = false;

    // Показываем тренировки и загружаем их
    trainingsSection.hidden = false;
    await loadTrainings();
}



// Создание и редактирование тренировки
trainingForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const token = localStorage.getItem("access_token");

    const trainingData = {
        title: trainingTitle.value,
        date: new Date(trainingDate.value).toISOString(),
        location: trainingLocation.value,
        description: trainingDescription.value
    };

    // Определяем метод и адрес запроса
    const isEditing = editingTrainingId !== null;

    const url = isEditing
        ? `http://127.0.0.1:8000/trainings/${editingTrainingId}`
        : "http://127.0.0.1:8000/trainings/";

    const method = isEditing ? "PUT" : "POST";

    try {
        const response = await fetch(url, {
            method: method,
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify(trainingData)
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Не удалось сохранить тренировку");
        }

        // Очищаем форму и сбрасываем режим редактирования
        trainingForm.reset();
        editingTrainingId = null;
        trainingForm.querySelector('button[type="submit"]').textContent = "Сохранить";
        trainingFormContainer.hidden = true;

        await loadTrainings();

        alert(isEditing
            ? "Тренировка успешно обновлена!"
            : "Тренировка успешно создана!");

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


// Получение списка тренировок
async function loadTrainings() {
    const token = localStorage.getItem("access_token");

    const response = await fetch("http://127.0.0.1:8000/trainings/", {
        headers: {
            "Authorization": `Bearer ${token}`
        }
    });

    const trainings = await response.json();

    if (!response.ok) {
        throw new Error(trainings.detail || "Не удалось загрузить тренировки");
    }

    // Очищаем предыдущий список
trainingsList.innerHTML = "";

// Перебираем все тренировки
trainings.forEach(function(training) {
    const trainingElement = document.createElement("div");

    const title = document.createElement("h3");
    title.textContent = training.title;

    const date = document.createElement("p");

const formattedDate = new Date(training.date).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
});

date.textContent = `Дата: ${formattedDate}`;

    const location = document.createElement("p");
    location.textContent = `Место: ${training.location}`;

    const description = document.createElement("p");
    description.textContent = training.description || "Описание отсутствует";


    // Кнопка редактирования для администратора
if (isAdmin) {
    const editButton = document.createElement("button");
    editButton.textContent = "Редактировать";

    editButton.addEventListener("click", function() {
        editingTrainingId = training.id;

        trainingTitle.value = training.title;
        trainingDate.value = training.date.slice(0, 16);
        trainingLocation.value = training.location;
        trainingDescription.value = training.description || "";
        trainingForm.querySelector('button[type="submit"]').textContent = "Сохранить изменения";

        trainingFormContainer.hidden = false;
        showTrainingFormButton.scrollIntoView();
    });

    trainingElement.appendChild(editButton);
}


  // Кнопка удаления для администратора
if (isAdmin) {
    const deleteButton = document.createElement("button");
    deleteButton.textContent = "Удалить";

    deleteButton.addEventListener("click", async function() {
        const confirmed = confirm("Удалить эту тренировку?");

        if (!confirmed) {
            return;
        }

        const token = localStorage.getItem("access_token");

        try {
            const response = await fetch(
                `http://127.0.0.1:8000/trainings/${training.id}`,
                {
                    method: "DELETE",
                    headers: {
                        "Authorization": `Bearer ${token}`
                    }
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Не удалось удалить тренировку");
            }

            await loadTrainings();

            alert("Тренировка успешно удалена!");

        } catch (error) {
            alert(error.message);
        }
    });

    trainingElement.appendChild(deleteButton);
}

    trainingElement.appendChild(title);
    trainingElement.appendChild(date);
    trainingElement.appendChild(location);
    trainingElement.appendChild(description);

    trainingsList.appendChild(trainingElement);
});
}