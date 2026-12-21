from pathlib import Path
import html as H

BASE = Path.cwd()
if not (BASE / 'manage.py').exists():
    raise SystemExit('Run from examfolder (where manage.py is)')

# ---------- .gitignore ----------
(BASE / '.gitignore').write_text("""venv/
env/
.venv/
__pycache__/
*.pyc
db.sqlite3
*.sqlite3
media/
.env
.idea/
.vscode/
report.html
report.pdf
""", encoding='utf-8')

# ---------- README.md ----------
readme = """# Сервис бронирования переговорных комнат с календарём и уведомлениями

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
    venv\\Scripts\\activate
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
"""
(BASE / 'README.md').write_text(readme, encoding='utf-8')

# ---------- helpers for report ----------
def rd(p):
    try:
        return (BASE / p).read_text(encoding='utf-8')
    except Exception:
        return '(файл не найден: ' + p + ')'

def esc(s):
    return H.escape(s)

SCREEN = BASE / 'screenshots'
imgs = sorted(SCREEN.glob('*.png')) if SCREEN.exists() else []

TITLES = {
    '01': 'Главная страница со списком комнат',
    '02': 'Форма бронирования',
    '03': 'Календарь занятости',
    '04': 'Проверка пересечений (ошибка валидации)',
    '05': 'Личный кабинет с моими бронями',
    '06': 'Письмо-уведомление (консольный вывод)',
    '07': 'Админ-панель Django с моделями',
}

def title_of(name):
    for k, v in TITLES.items():
        if name.startswith(k):
            return v
    return name

screens_html = ''
if not imgs:
    screens_html = '<p style="color:#a00">Скриншоты не найдены в screenshots/.</p>'
for im in imgs:
    screens_html += (
        '<div class="shot"><h4>' + esc(title_of(im.name)) +
        ' <span class="fname">(' + esc(im.name) + ')</span></h4>'
        '<img src="screenshots/' + im.name + '"></div>'
    )

model_files = ['accounts/models.py', 'rooms/models.py', 'bookings/models.py', 'notifications/models.py']
models_html = ''
for f in model_files:
    models_html += '<h4>' + esc(f) + '</h4><pre>' + esc(rd(f)) + '</pre>'

code_files = [
    ('bookings/forms.py', 'Формы бронирования (ModelForm, валидация)'),
    ('bookings/views.py', 'Вьюхи броней: создание, редактирование, отмена, календарь, повторяющиеся брони'),
    ('rooms/views.py', 'CRUD комнат и фильтры'),
    ('accounts/views.py', 'Регистрация и личный кабинет'),
    ('accounts/forms.py', 'Форма регистрации'),
    ('bookings/utils.py', 'Отправка email + журнал Notification'),
    ('notifications/management/commands/send_reminders.py', 'Management-команда: напоминания за 15 минут'),
    ('api/views.py', 'REST API: /api/rooms/, /api/bookings/ (GET/POST)'),
    ('templates/bookings/calendar.html', 'Шаблон календаря (FullCalendar 6, ru locale)'),
    ('templates/rooms/room_detail.html', 'Карточка комнаты: фото, оборудование, описание, брони'),
]
code_html = ''
for f, desc in code_files:
    code_html += '<h4>' + esc(f) + ' — <span class="desc">' + esc(desc) + '</span></h4><pre>' + esc(rd(f)) + '</pre>'

doc = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Отчёт: Сервис бронирования переговорных комнат</title>
<style>
  body { font-family: Arial, "Segoe UI", sans-serif; margin: 0; color: #111; font-size: 11pt; line-height: 1.35; }
  .page { padding: 20mm 18mm; }
  .title-page { min-height: 100vh; display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; }
  .title-page h1 { font-size: 22pt; margin: 0 0 14mm; line-height: 1.2; }
  .title-page table { border-collapse: collapse; font-size: 12pt; }
  .title-page td { padding: 5px 10px; text-align: left; }
  h2 { font-size: 15pt; border-bottom: 2px solid #333; padding-bottom: 4px; margin-top: 12mm; }
  h4 { margin: 6mm 0 2mm; font-size: 11pt; background: #eef2f9; padding: 4px 8px; border-radius: 4px; }
  .desc { font-weight: normal; color: #475569; font-size: 10pt; }
  .fname { font-weight: normal; color: #64748b; font-size: 10pt; }
  pre { background: #f6f8fa; border: 1px solid #ddd; border-radius: 6px; padding: 8px 10px;
        font-size: 8.5pt; line-height: 1.25; white-space: pre-wrap; word-wrap: break-word;
        font-family: Consolas, "Courier New", monospace; }
  .shot { page-break-inside: avoid; margin: 8mm 0; }
  .shot img { max-width: 100%; border: 1px solid #cbd5e1; border-radius: 6px; }
  ul { margin: 4px 0; }
  @page { size: A4; margin: 12mm; }
  @media print {
    .page { padding: 0; }
    h2 { page-break-before: always; }
    h2:first-of-type { page-break-before: avoid; }
    .title-page { min-height: auto; padding-top: 60mm; }
  }
</style>
</head>
<body>

<div class="page title-page">
  <h1>Сервис бронирования переговорных комнат<br>с календарём и уведомлениями</h1>
  <table>
    <tr><td>ФИО:</td><td>Баишев Иван</td></tr>
    <tr><td>Группа:</td><td>Б-ИСиТ-24</td></tr>
    <tr><td>Дисциплина:</td><td>Web-технологии</td></tr>
    <tr><td>Вариант / задание:</td><td>Сервис бронирования переговорных комнат</td></tr>
    <tr><td>Дата:</td><td>21 декабря 2026 г.</td></tr>
  </table>
</div>

<div class="page">

<h2>1. Анализ предметной области</h2>
<p><b>Сущности:</b></p>
<ul>
  <li><b>User</b> — пользователь системы. Поля: username, email, role (employee / manager / admin), стандартные поля AbstractUser.</li>
  <li><b>Room</b> — переговорная комната. Поля: name, capacity, equipment, description, floor, photo.</li>
  <li><b>Booking</b> — бронирование. Поля: room, user, date, start_time, end_time, topic, host, description, participants, recurring_weekly, parent, status, reminder_sent.</li>
  <li><b>Notification</b> — журнал уведомлений. Поля: user, booking, subject, message, created_at, sent_at.</li>
</ul>
<p><b>Связи:</b></p>
<ul>
  <li><b>User 1 → N Booking</b> — пользователь создаёт брони (ForeignKey Booking.user).</li>
  <li><b>Room 1 → N Booking</b> — у комнаты много броней (ForeignKey Booking.room).</li>
  <li><b>User 1 → N Notification</b> — пользователь получает уведомления.</li>
  <li><b>Booking 1 → N Notification</b> — по брони может быть несколько уведомлений.</li>
  <li><b>Booking → Booking</b> — parent для повторяющихся (еженедельных) броней на 4 недели вперёд.</li>
</ul>
<p><b>Бизнес-правила:</b> время начала раньше окончания; участников не больше вместимости; пересечение по комнате/дате/времени среди активных броней запрещено.</p>

<h2>2. Модели данных (models.py)</h2>
__MODELS__

<h2>3. Архитектура приложения</h2>
<p>Проект построен по архитектуре <b>MTV</b> (Model–Template–View), разбит на 5 приложений:</p>
<pre>examfolder/
├── manage.py
├── requirements.txt
├── config/              settings.py, urls.py, wsgi.py, asgi.py
├── accounts/            User (роль), регистрация/вход, профиль
├── rooms/               CRUD комнат, фильтры
├── bookings/            брони, валидация пересечений, календарь, utils
├── notifications/       журнал Notification, send_reminders, console backend
├── api/                 REST API (/api/rooms/, /api/bookings/)
├── templates/           base.html + шаблоны приложений (Bootstrap 5)
├── media/               загруженные фото комнат
└── screenshots/         скриншоты для отчёта</pre>
<p><b>URL-маршруты:</b></p>
<pre>/                        — список комнат
/rooms/&lt;id&gt;/             — карточка комнаты
/rooms/create/           — создание (Manager/Admin)
/rooms/&lt;id&gt;/edit/        — редактирование (Manager/Admin)
/rooms/&lt;id&gt;/delete/      — удаление (Manager/Admin)
/accounts/register/      — регистрация
/accounts/login/         — вход
/accounts/profile/       — личный кабинет
/bookings/create/        — форма бронирования
/bookings/my/            — мои брони
/bookings/calendar/      — календарь (FullCalendar)
/bookings/events/        — JSON для календаря
/api/rooms/              — REST API: комнаты
/api/bookings/           — REST API: GET по дате, POST создание
/admin/                  — админ-панель Django</pre>
<p><b>Безопасность:</b> CSRF во всех POST-формах; @login_required; проверка прав для комнат и броней; валидация моделей и форм.</p>

<h2>4. Скриншоты</h2>
__SCREENS__

<h2>5. Фрагменты кода ключевых модулей</h2>
__CODE__

<h2>6. README / инструкция запуска</h2>
<pre>__README__</pre>

<h2>7. Ссылка на Git-репозиторий</h2>
<p>Ссылка: <b>https://github.com/ВАШ_ЛОГИН/ВАШ_РЕПО</b></p>

</div>
</body>
</html>"""

doc = doc.replace('__MODELS__', models_html)
doc = doc.replace('__SCREENS__', screens_html)
doc = doc.replace('__CODE__', code_html)
doc = doc.replace('__README__', esc(rd('README.md')))

(BASE / 'report.html').write_text(doc, encoding='utf-8')
print('OK: .gitignore, README.md and report.html written.')
print('Screenshots embedded:', len(imgs))
print('Open report.html in Edge -> Ctrl+P -> Save as PDF -> report.pdf')