# Сервис бронирования переговорных комнат с календарём и уведомлениями

Учебный проект по дисциплине Web-технологии.
Выполнил: Баишев Иван, группа Б-ИСиТ-24.

Django-приложение для бронирования переговорных комнат: список комнат с фильтрами, проверка пересечений, календарь занятости (FullCalendar), email-уведомления, роли пользователей и REST API.

## Стек
- Django 5.x
- SQLite
- Bootstrap 5 + FullCalendar 6
- django.core.mail (консольный backend)
- Кастомная модель пользователя accounts.User с полем role

## Быстрый запуск
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Открыть http://127.0.0.1:8000/

Выдать суперпользователю роль администратора:
    python manage.py shell
    >>> from accounts.models import User
    >>> User.objects.filter(username='admin').update(role='admin')
    >>> exit()

## Функциональность
### Аутентификация и роли
- Стандартная django.contrib.auth + кастомная модель User с полем role.
- Роли: Сотрудник (employee), Менеджер (manager), Администратор (admin).
- Регистрация /accounts/register/, вход /accounts/login/, выход, личный кабинет /accounts/profile/.

### Управление комнатами
- CRUD: /rooms/, /rooms/create/, /rooms/<id>/edit/, /rooms/<id>/delete/.
- Создавать/редактировать/удалять может только Manager или Admin.
- Поля: название, вместимость, оборудование, описание, этаж, фото.
- Фильтры в списке: вместимость (от), оборудование, этаж.

### Бронирование
- Создание /bookings/create/: комната, дата, время начала/окончания, тема, организатор/хост, описание, количество участников, «повторять еженедельно (4 недели)».
- Проверка пересечений в Booking.clean(): пересечение по комнате, дате, времени и статусу active -> ValidationError «Это время уже занято другой бронью».
- Дополнительная валидация: start_time < end_time, participants <= room.capacity.
- Редактирование и отмена — только автор брони или администратор.
- Повторяющиеся брони: при recurring_weekly=True создаются дочерние брони на 4 недели вперёд.

### Календарь
- /bookings/calendar/ — FullCalendar 6 (день/неделя/месяц), русская локаль.
- Цветовая индикация: синий — свои брони, серый — чужие.
- Фильтр по комнате.
- JSON-эндпоинт /bookings/events/?start=...&end=...&room=...

### Уведомления
- Email при создании и отмене брони через django.core.mail.send_mail + ReadableConsoleEmailBackend.
- Журнал уведомлений в БД (notifications.Notification).
- Напоминание за 15 минут до начала — management-команда:
    python manage.py send_reminders
  Запускать по cron / Планировщику задач Windows.

### REST API
- GET /api/rooms/ — список комнат.
- GET /api/bookings/?date=YYYY-MM-DD — брони на дату (требует аутентификации).
- POST /api/bookings/ — создание брони (требует аутентификации).

## Структура проекта
    examfolder/
    ├── manage.py
    ├── requirements.txt
    ├── config/
    ├── accounts/
    ├── rooms/
    ├── bookings/
    ├── notifications/
    ├── api/
    ├── templates/
    ├── media/
    └── screenshots/

## Скриншоты
См. папку screenshots/:
1. 01_rooms.png — главная страница со списком комнат
2. 02_booking_form.png — форма бронирования
3. 03_calendar.png — календарь занятости
4. 04_overlap_error.png — проверка пересечения
5. 05_profile_my_bookings.png — личный кабинет с моими бронями
6. 06_email_console.png — письмо-уведомление (консоль)
7. 07_admin_panel.png — админ-панель Django

## Отчёт
    python make_report.py
Открыть report.html в браузере -> Ctrl+P -> «Сохранить как PDF».

## Автор
Баишев Иван, группа Б-ИСиТ-24, Инженерный факультет, 2026 г.
