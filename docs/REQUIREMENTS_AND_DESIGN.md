# Requirements and Design

## Contents

- [Requirements](#requirements)
  - [Scope](#scope)
  - [User stories](#user-stories)
  - [Non-functional requirements](#non-functional-requirements)
  - [Assumptions](#assumptions)
- [Design](#design)
  - [Screens](#screens)
  - [Data model](#data-model)
  - [Architecture](#architecture)
  - [API endpoints](#api-endpoints)

## Requirements

The Clinic Appointment Booking System lets patients book, view, cancel and reschedule appointments with a clinic's doctors. Staff use it to view each day's appointments, record attendance, and maintain doctors and their working hours.

There are two roles: **patient** and **staff**.

### Scope

**In scope**

- User stories CB-3 to CB-13
- Seeded staff accounts, doctors and working hours
- Deployment to Render (API and database) and Vercel (frontend)
- Sample data only

**Out of scope**

- Staff self-registration and a separate admin role (see D1 in [DECISIONS.md](DECISIONS.md))
- Login rate limiting: a possible future "Could" story, needed before any real use
- Staff booking, cancelling or rescheduling on behalf of patients
- Removing doctors
- Lunch breaks, doctor leave and public holidays
- Email or SMS notifications
- Password reset and email verification
- Appointment history for patients
- Payments and medical records
- Multiple clinics or timezones

### User stories

#### Priorities

| Story | Title | Priority | Reason |
|---|---|---|---|
| CB-3 | Create an account | Must | Patients need an account before they can book. |
| CB-4 | Log in | Must | Every protected action depends on identity and role. |
| CB-5 | See doctors | Must | First step of booking. |
| CB-6 | Book an appointment | Must | Core purpose of the system. |
| CB-7 | See upcoming appointments | Must | Patients need to confirm and find their bookings; CB-8 starts here. |
| CB-8 | Cancel an appointment | Must | Without it, unwanted slots stay blocked. |
| CB-9 | Reschedule an appointment | Should | Useful, but cancelling and rebooking is a workaround. |
| CB-10 | View a day's appointments | Must | Main staff need; CB-11 starts here. |
| CB-11 | Mark completed or no-show | Must | Small, and CB-8 AC-4 depends on these statuses. |
| CB-12 | Add and update doctors | Could | Seeded data covers it, it rarely changes, and no other story needs it. |
| CB-13 | Set working hours | Should | Seeded at first, but hours change and they control every slot. |

After the Must stories, the build order is CB-13, CB-9, then CB-12.

#### CB-3 Create an account (Must)

As a new patient, I want to create an account with my name, email and password, so that I can book and manage my appointments.

- **AC-1 Successful registration:** Given I am a new visitor, when I submit a name, valid email and valid password, then a patient account is created and I can log in.
- **AC-2 Email already in use:** Given an account exists with that email (ignoring upper/lower case), when I register with it, then no account is created and I am told the email is already registered.
- **AC-3 Invalid input:** Given a blank name, badly formed email or password under 8 characters or over 72 bytes (the bcrypt limit), when I submit, then no account is created and each invalid field shows a message.
- **AC-4 No staff sign-up:** Given I am registering, when my request tries to set a staff role, then I never receive staff access.

#### CB-4 Log in (Must)

As a patient or staff member, I want to log in securely, so that only I can access what my role allows.

- **AC-1 Successful login:** Given I have an account, when I enter the correct email and password, then I am logged in and see the pages for my role.
- **AC-2 Wrong details:** Given the email is unknown or the password is wrong, when I log in, then I am refused with the same message in both cases.
- **AC-3 Wrong role:** Given I am logged in as a patient, when I request a staff page or action, then it is rejected and no staff data is returned.
- **AC-4 Session ended:** Given my session has expired or I logged out, when I open a protected page, then I am asked to log in.

#### CB-5 See doctors (Must)

As a patient, I want to see a list of doctors and their specialisations, so that I can choose the right doctor.

- **AC-1 Doctor list:** Given I am a logged-in patient, when I open the doctors page, then I see every doctor's name and specialisation.
- **AC-2 Empty list:** Given there are no doctors, when I open the page, then I see a "no doctors available" message.
- **AC-3 Load failure:** Given the list cannot be loaded, when I open the page, then I see an error and can retry.

#### CB-6 Book an appointment (Must)

As a patient, I want to choose a doctor and one of their free time slots, so that I can book a consultation.

- **AC-1 Successful booking:** Given I am a logged-in patient and a doctor has an available slot, when I select the doctor and slot and confirm, then an appointment is created, appears in my upcoming appointments, and the slot is no longer shown as available to other patients.
- **AC-2 Slot already taken:** Given a slot has already been booked by another patient (including two patients booking at the same moment), when I try to book it, then the booking is rejected and I am told the slot is no longer available.
- **AC-3 Booking in the past:** Given I am choosing a slot, when I try to book a date or time that has already passed, then the booking is rejected and I am told past appointments cannot be booked.
- **AC-4 Doctor unavailable:** Given the doctor is not working at the selected date or time, when I try to book it, then the booking is rejected and I am told the doctor is not available at that time.
- **AC-5 Not logged in:** Given I am not logged in, when I try to confirm a booking, then the booking is rejected and I am asked to log in.
- **AC-6 Overlapping booking:** Given I already have an appointment at a certain time, when I try to book another appointment at the same time with any doctor, then the booking is rejected and I am told I already have an appointment then.
- **AC-7 View free slots:** Given I am a logged-in patient, when I choose a doctor and date, then I see only free, future slots within that doctor's working hours, or a message that none are available.
- **AC-8 Too far ahead:** Given a date more than 30 days ahead, when I try to book it, then the booking is rejected and I am told the booking limit.
- **AC-9 Staff cannot book:** Given I am logged in as staff, when I try to book an appointment, then the request is rejected as not permitted.

#### CB-7 See upcoming appointments (Must)

As a patient, I want to see my upcoming appointments, so that I can keep track of them.

- **AC-1 Upcoming list:** Given I have upcoming appointments, when I open my appointments, then I see each one's doctor, specialisation, date and time, soonest first.
- **AC-2 Excluded appointments:** Given I have cancelled, completed, no-show or past appointments, when I open the list, then they are not shown.
- **AC-3 No appointments:** Given I have no upcoming appointments, when I open the list, then I see a message and a link to book.
- **AC-4 Only my own:** Given other patients have appointments, when I open the list, then I never see theirs.

#### CB-8 Cancel an appointment (Must)

As a patient, I want to cancel an upcoming appointment, so that the slot is freed if I can't attend.

- **AC-1 Successful cancellation:** Given I am a logged-in patient with an upcoming appointment, when I cancel it and confirm, then its status changes to cancelled and it no longer appears in my upcoming appointments.
- **AC-2 Someone else's appointment:** Given an appointment belongs to another patient, when I try to cancel it, then the request is rejected, the appointment is not changed, and the response does not reveal that the appointment exists.
- **AC-3 Already cancelled:** Given an appointment is already cancelled, when I try to cancel it again, then I am told it is already cancelled.
- **AC-4 Completed or no-show:** Given an appointment is marked completed or no-show, when I try to cancel it, then the cancellation is rejected and I am told completed or no-show appointments cannot be cancelled.
- **AC-5 Slot released:** Given I cancelled an upcoming appointment, when another patient views that doctor's availability, then the slot is available again, as long as it is still within the doctor's working hours and not in the past.
- **AC-6 Past appointment:** Given an appointment's time has already passed but it is still marked booked, when I try to cancel it, then the cancellation is rejected and I am told past appointments cannot be cancelled.
- **AC-7 Not logged in:** Given I am not logged in, when I try to cancel an appointment, then the request is rejected and I am asked to log in.

#### CB-9 Reschedule an appointment (Should)

As a patient, I want to reschedule an appointment to another free slot, so that I can move it to a time that suits me.

- **AC-1 Successful reschedule:** Given I have an upcoming appointment, when I choose another free slot with the same doctor and confirm, then the appointment moves to it and the old slot is released.
- **AC-2 Invalid new slot:** Given the new slot is taken, past, outside working hours, more than 30 days ahead or clashes with another of my appointments, when I confirm, then I am told why and my original appointment is unchanged.
- **AC-3 Cannot be rescheduled:** Given my appointment is cancelled, completed, no-show or past, when I try to reschedule it, then the request is rejected and I am told why.
- **AC-4 Someone else's appointment:** Given an appointment belongs to another patient, when I try to reschedule it, then the request is rejected, the appointment is not changed, and the response does not reveal that it exists.

#### CB-10 View a day's appointments (Must)

As a staff member, I want to view all appointments for a chosen day, so that I can prepare for the day and manage patient flow.

- **AC-1 Day list:** Given I am logged in as staff, when I choose a day, then I see all its appointments, whatever their status, in time order with time, doctor, patient name and email, and status.
- **AC-2 Default day:** Given I am logged in as staff, when I open the page, then today in clinic time is shown.
- **AC-3 Empty day:** Given a day has no appointments, when I choose it, then I see a message saying so.
- **AC-4 Patients blocked:** Given I am logged in as a patient, when I request the day view, then it is rejected and no appointment data is returned.

#### CB-11 Mark completed or no-show (Must)

As a staff member, I want to mark an appointment as completed or no-show, so that the clinic keeps accurate records.

- **AC-1 Successful update:** Given a booked appointment whose start time has been reached, when I mark it completed or no-show as staff, then the new status is saved and shown in the day view.
- **AC-2 Too early:** Given an appointment has not started, when I try to mark it as staff, then the update is rejected and I am told why.
- **AC-3 Cancelled appointment:** Given an appointment is cancelled, when I try to mark it as staff, then the update is rejected and I am told why.
- **AC-4 Correcting a mistake:** Given an appointment is completed or no-show, when I switch it to the other status as staff, then it is updated. It cannot return to booked.
- **AC-5 Patients blocked:** Given I am logged in as a patient, when I try to mark any appointment, then the request is rejected and nothing changes.

#### CB-12 Add and update doctors (Could)

As a staff member, I want to add and update doctor information, so that patients see accurate details.

- **AC-1 Add a doctor:** Given I am logged in as staff, when I save a doctor with a name and specialisation, then the doctor appears in the patient list, with no free slots until working hours are set.
- **AC-2 Update a doctor:** Given a doctor exists, when I change the name or specialisation as staff, then patients see the new details and existing appointments are kept.
- **AC-3 Invalid input:** Given the name or specialisation is blank, when I save as staff, then nothing is saved and the field shows a message.
- **AC-4 Patients blocked:** Given I am logged in as a patient, when I try to add or update a doctor, then the request is rejected and nothing changes.

#### CB-13 Set working hours (Should)

As a staff member, I want to set and update doctors' working hours, so that patients can see which slots are free.

- **AC-1 Set hours:** Given I am logged in as staff, when I set a start and end time for a doctor's weekday, then free slots for that weekday follow the new hours.
- **AC-2 Day off:** Given a doctor has no hours on a weekday, when a patient views that day, then no slots are shown.
- **AC-3 Invalid hours:** Given the end is not after the start, or a time is not on :00 or :30, when I save as staff, then nothing changes and I am told why.
- **AC-4 Existing bookings:** Given upcoming appointments fall outside the new hours, when I save as staff, then the hours are saved, those appointments stay booked, and I see a list of them.
- **AC-5 Patients blocked:** Given I am logged in as a patient, when I try to change working hours, then the request is rejected and nothing changes.

### Non-functional requirements

**Security**

- Passwords are stored only as salted bcrypt hashes.
- Sessions expire after 60 minutes.
- The server checks role and ownership on every request.
- The patient's identity comes from the session, never from the request body.
- Secrets are kept in environment variables and never committed to Git.
- The deployed system uses HTTPS.

**Validation**

- The server validates all input. Browser checks are only for convenience.
- The database enforces unique emails.
- The database also prevents double booking, even for simultaneous requests: at most one booked appointment per doctor and start time, and one per patient and start time. Cancelled appointments do not count.

**Error messages**

- Messages use plain language and say what went wrong and what to do next.
- All errors use one consistent format and suitable HTTP status codes.
- Stack traces and database errors are never shown to users.

**Performance**

- With about 10 doctors and 1,000 appointments, normal requests respond within 1 second on a development machine.

**Data privacy**

- Only sample data is used.
- Patients can see only their own appointments and details.
- Only name, email and password are collected. No medical details or reason for visit are stored.
- Logs contain no passwords, session tokens or patient details.

**Usability**

- Pages work at phone and desktop widths.
- Form fields have labels.
- Cancelling an appointment asks for confirmation.

**Testability**

- Every acceptance criterion of a Must story has at least one test, automated where practical.
- Simultaneous booking is tested against PostgreSQL.
- Tests can control the current time.

**Traceability**

- Users and appointments record when they were created, and appointments when they were last changed.

### Assumptions

**Definitions**

- **Past:** a slot or appointment is past once its start time is reached, in clinic time.
- **Upcoming:** an appointment is upcoming if its status is booked and its start time is later than now.
- **Booking limit:** patients can book from today up to 30 days ahead.
- **Statuses:** booked, cancelled, completed and no-show. Only booked appointments hold a slot.

**Clinic and slots**

- There is one clinic, and its timezone is Asia/Kolkata.
- Slots are 30 minutes long with no gaps between them.
- Working hours are a weekly pattern with one time range per day. They do not cross midnight.
- Working hours start and end on :00 or :30, so two slots either share a start time or do not overlap.
- A time that does not match a slot, such as 10:07, or that runs past closing time counts as "doctor not available".

**Order of checks**

When several rules fail at once, the first failure in this order is reported. Login and role are always checked first, except that malformed JSON gets 422 before the login check (see D11 in [DECISIONS.md](DECISIONS.md)).

- **Booking:** past, too far ahead, doctor unavailable, patient's own overlap, slot taken.
- **Cancelling:** ownership, already cancelled, completed or no-show, past.

**Behaviour**

- Patients can cancel or reschedule right up to the start time.
- Rescheduling keeps the same doctor. To change doctor, a patient cancels and books again.
- If a change in working hours affects a booking, staff contact the patient outside the system, and the patient makes any change.
- An appointment that staff never mark stays booked, but leaves the patient's upcoming list once its start time is reached.
- Registration reveals when an email is already registered. This is accepted for clarity because only sample data is used.

## Design

### Screens

**Navigation bar (shared)**

- Patient: Doctors, My Appointments, Log out
- Staff: Daily Schedule, Working Hours, Doctors, Log out
- After login, patients go to My Appointments and staff go to Daily Schedule.

#### Login (CB-4)
![Login](design/wireframes/01-login.png)

**User:** anyone

**Shows:** email field, password field, "Log in" button, "Create a new account" link, error message area. After login, patients go to My Appointments and staff go to Daily Schedule.

#### Patient Registration (CB-3)
![Patient Registration](design/wireframes/02-register.png)

**User:** anyone (new patients)

**Shows:** full name field, email field, password field (minimum 8 characters), confirm password field, "Create Account" button, link back to login, a message under each invalid field (e.g. "This email is already registered" under the email field).

#### Available Doctors (CB-5)
![Available Doctors](design/wireframes/03-doctors.png)

**User:** patient

**Shows:** list of doctors with name and specialisation, a "Book" button for each doctor, "No doctors available" message when the list is empty, error message with a "Retry" button if the list can't load. Optional: filter by specialisation.

#### Book Appointment (CB-6)
![Book Appointment](design/wireframes/04-book-appointment.png)

**User:** patient

**Shows:** selected doctor's name and specialisation, date picker (today up to 30 days ahead), list of free time slots for the chosen date, "No free slots" message when there are none, "Confirm booking" button, success message, error message area (e.g. slot no longer available, you already have an appointment at that time).

#### My Appointments (CB-7, CB-8, CB-9)
![My Appointments](design/wireframes/05-my-appointments.png)

**User:** patient (landing page)

**Shows:** list of upcoming appointments, soonest first, with doctor's name, specialisation, date and time; "Cancel" button with a confirmation dialog; "Reschedule" button (opens free slots for the same doctor); "No upcoming appointments" message with a link to book; success and error message area.

#### Daily Schedule (CB-10, CB-11)
![Daily Schedule](design/wireframes/06-daily-schedule.png)

**User:** staff (landing page)

**Shows:** date selector (defaults to today), list of that day's appointments in time order with time, doctor's name, patient's name, patient's email and status (booked, cancelled, completed, no-show); "Mark completed" and "Mark no-show" buttons shown only once an appointment's start time has been reached; option to switch between completed and no-show; "No appointments on this day" message.

#### Manage Working Hours (CB-13)
![Manage Working Hours](design/wireframes/07-working-hours.png)

**User:** staff

**Shows:** doctor selector; for each weekday (Monday to Sunday), a start time and end time in :00 or :30 steps, or "Day off"; "Save" button; validation message (e.g. end must be after start); after saving, a list of upcoming appointments that now fall outside the new hours.

#### Manage Doctors (CB-12)
![Manage Doctors](design/wireframes/08-manage-doctors.png)

**User:** staff

**Shows:** list of doctors with name and specialisation, "Add doctor" button, "Edit" button for each doctor, a form with name and specialisation fields and "Save" and "Cancel" buttons, a message under each invalid field, success and error message area.

### Data model

There are four tables. All times are shown and checked in clinic time (Asia/Kolkata).

```mermaid
erDiagram
    USERS ||--o{ APPOINTMENTS : "books (patient)"
    DOCTORS ||--o{ APPOINTMENTS : "has"
    DOCTORS ||--o{ WORKING_HOURS : "works"

    USERS {
        integer id PK
        text name
        text email UK
        text password_hash
        enum role
        timestamptz created_at
    }
    DOCTORS {
        integer id PK
        text name
        text specialisation
    }
    WORKING_HOURS {
        integer id PK
        integer doctor_id FK
        integer day_of_week
        time start_time
        time end_time
    }
    APPOINTMENTS {
        integer id PK
        integer patient_id FK
        integer doctor_id FK
        timestamptz start_time
        enum status
        timestamptz created_at
        timestamptz updated_at
    }
```

`timestamptz` is a timestamp with timezone.

#### users

| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| name | text | Required |
| email | text | Required, unique ignoring upper/lower case |
| password_hash | text | Required, bcrypt hash |
| role | enum: patient, staff | Required, default patient |
| created_at | timestamptz | Required, set automatically, for traceability |

#### doctors

| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| name | text | Required |
| specialisation | text | Required |

#### working_hours

| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| doctor_id | integer | Required, foreign key to doctors.id |
| day_of_week | integer | Required, 0 (Monday) to 6 (Sunday) |
| start_time | time | Required, on :00 or :30 |
| end_time | time | Required, on :00 or :30, after start_time |

Each doctor has at most one row per weekday. No row means a day off.

#### appointments

| Column | Type | Rules |
|---|---|---|
| id | integer | Primary key |
| patient_id | integer | Required, foreign key to users.id |
| doctor_id | integer | Required, foreign key to doctors.id |
| start_time | timestamptz | Required, on :00 or :30; the slot lasts 30 minutes |
| status | enum: booked, cancelled, completed, no_show | Required, default booked |
| created_at | timestamptz | Required, set automatically, for traceability |
| updated_at | timestamptz | Required, updated on every change, for traceability |

Rescheduling changes `start_time` on the same row. Cancelling changes `status`; the row is kept.

#### Constraints

**Enforced by the database**

- **One booking per doctor and time:** unique index on (doctor_id, start_time) for booked appointments only. Rejects the second of two simultaneous requests, and frees the slot on cancellation. Supports CB-6 AC-2, CB-8 AC-5 and CB-9 AC-1 and AC-2.
- **One booking per patient and time:** unique index on (patient_id, start_time) for booked appointments only. Supports CB-6 AC-6 and CB-9 AC-2.
- **Appointments start on :00 or :30:** appointments cannot partly overlap, which the two rules above rely on. Supports CB-6 AC-2, AC-4 and AC-6.
- **Unique email:** unique index on the lowercase email. Supports CB-3 AC-2.
- **One row per doctor and weekday:** unique (doctor_id, day_of_week). Supports CB-13 AC-1 and AC-2.
- **Valid working hours:** day_of_week is 0 to 6, times are on :00 or :30, and end_time is after start_time. Supports CB-13 AC-3.
- **Foreign keys:** every appointment has an existing user and doctor, and working hours belong to an existing doctor. Supports CB-7 AC-1 and CB-10 AC-1.
- **Default role is patient:** an account is never staff by accident. Supports CB-3 AC-4.

**Enforced by the API**

- No past bookings, the 30-day limit and the doctor's working hours: CB-6 AC-3, AC-4 and AC-8.
- Only patients can book: CB-6 AC-9.
- Allowed status changes, with the appointment row locked while it is checked and changed: CB-8 AC-3, AC-4 and AC-6, CB-9 AC-3, CB-11 AC-2 to AC-4.
- If the database rejects a booking, the API checks the patient's own bookings first and then reports either "you already have an appointment then" or "the slot is no longer available": CB-6 AC-2 and AC-6.

### Architecture

```mermaid
flowchart LR
    subgraph Device["User's device"]
        Browser["Browser<br/>runs the React app"]
    end
    subgraph Vercel
        Frontend["Frontend files<br/>React + Vite + Tailwind"]
    end
    subgraph Render
        API["API<br/>FastAPI + SQLAlchemy"]
        DB[("PostgreSQL")]
    end
    Frontend -->|"HTTPS: page files"| Browser
    Browser -->|"HTTPS: JSON + Bearer token"| API
    API -->|"SQL"| DB
```

Vercel only delivers the frontend files. The React app runs in the browser and calls the API directly.

| Part | Technology | Local | Production |
|---|---|---|---|
| Frontend | React, Vite, Tailwind | Vite development server | Vercel |
| API | FastAPI, SQLAlchemy | Runs on the developer's machine | Render |
| Database | PostgreSQL | Docker | Render PostgreSQL |

**Database changes**

- The schema is created and changed only through Alembic migrations (D2). Migrations run before a new version of the API starts.

**Authentication**

- Passwords are hashed with bcrypt at registration and checked at login (D6).
- Login returns a signed JWT that expires after 60 minutes, together with the user's role. The token contains only the user id and expiry time.
- The frontend keeps the token in sessionStorage and sends it in an `Authorization: Bearer` header. Logging out deletes it.

**Authorisation**

- Register, login and the health check are public. Every other endpoint requires a valid token.
- The API loads the user from the database on each request and checks their role.
- For a patient's appointment, the API also checks ownership. Another patient's appointment gets the same "not found" response as one that does not exist.

**Configuration and security**

- The database URL, JWT secret, allowed frontend origin and seeded staff password are environment variables, never stored in Git.
- The frontend's only setting is the API address. Frontend settings are visible in the browser, so they never contain secrets.
- CORS allows only the frontend's origin. It limits browsers only, so it does not replace the token and role checks.
- Production uses HTTPS.
- URLs contain only ids and dates, so patient details do not reach the server logs.
- The API works out "today" and "past" in Asia/Kolkata, whatever the server's own timezone.
- Vercel sends every page address to the React app, so refreshing a page works.

#### Request flow

Example: a patient books an appointment.

1. The patient selects a slot and clicks "Confirm booking".
2. The browser sends `POST /appointments` with the doctor id, start time and Bearer token.
3. The API checks the token's signature and expiry, loads the user and checks that they are a patient.
4. The API validates the input, then checks the booking rules in order: past, too far ahead, doctor unavailable, patient's own overlap, slot taken.
5. SQLAlchemy inserts the appointment. The patient id comes from the token, not the request.
6. PostgreSQL applies the unique indexes. If another request took the slot first, the insert is rejected (D8).
7. The API returns 201 with the new appointment, or an error with a clear message.
8. The browser shows the success or error message.

### API endpoints

| Method | Path | Access | Purpose | Stories |
|---|---|---|---|---|
| GET | `/health` | public | Check that the API is running | – |
| POST | `/auth/register` | public | Create a patient account | CB-3 |
| POST | `/auth/login` | public | Log in; returns the token and role | CB-4 |
| GET | `/doctors` | patient, staff | List doctors with their specialisations | CB-5, CB-12, CB-13 |
| POST | `/doctors` | staff | Add a doctor | CB-12 |
| PATCH | `/doctors/{id}` | staff | Update a doctor's name or specialisation | CB-12 |
| GET | `/doctors/{id}/slots?date=` | patient | List a doctor's free slots on a date | CB-6, CB-9 |
| GET | `/doctors/{id}/working-hours` | staff | Show a doctor's weekly hours | CB-13 |
| PUT | `/doctors/{id}/working-hours` | staff | Replace a doctor's weekly hours; returns upcoming appointments now outside them | CB-13 |
| POST | `/appointments` | patient | Book a slot | CB-6 |
| GET | `/appointments/mine` | patient | List my upcoming appointments | CB-7 |
| PATCH | `/appointments/{id}` | patient (owner) | Reschedule to another slot with the same doctor | CB-9 |
| POST | `/appointments/{id}/cancel` | patient (owner) | Cancel an appointment | CB-8 |
| GET | `/appointments?date=` | staff | List all appointments on a day; defaults to today | CB-10 |
| PATCH | `/appointments/{id}/status` | staff | Mark completed or no-show, or switch between them | CB-11 |

Logging out needs no endpoint, because the frontend deletes the token.

#### Error responses

All errors use the same JSON format: a code, a message for the user and, for invalid input, a message per field.

| Status | Used when |
|---|---|
| 401 | Not logged in, session expired, or wrong email or password |
| 403 | Logged in with the wrong role |
| 404 | Not found, or the appointment belongs to another patient |
| 409 | Conflict: email already registered, slot taken, overlapping appointment, or the appointment's status or time does not allow the change |
| 422 | Invalid input, including a slot that is past, too far ahead or outside the doctor's working hours |
