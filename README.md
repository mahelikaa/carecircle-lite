# CareCircle Lite

A small web app that gives one family a shared place to coordinate an ageing parent's care for the day: which tasks are overdue, which are still to do, and who did what and when. It also has an "Ask about today" box that streams an answer built from the day's tasks.

Built as the take-home project for the Full-Stack Engineer Intern role at Kedara.

## Run it

You need Docker.

```bash
docker compose up --build
```

- App: http://localhost:5173 (pick who you are, e.g. "I'm Ravi")
- API docs: http://localhost:8001/docs

The database starts with one care recipient (Mum) and two family members (Ravi and Priya). Add tasks from the form at the bottom of the screen.

To start from an empty database again:

```bash
docker compose down -v
```

### Run the tests

The tests run on the host against the Postgres container. They create and use a separate `carecircle_test` database, so they never touch the app's data.

```bash
docker compose up -d db
cd api
uv run pytest -v
```

12 tests: 4 for the today logic, 4 for the API against a real database, 4 for the assistant.

### Run without Docker (for development)

```bash
docker compose up -d db
cd api && uv run uvicorn app.main:app --reload --port 8001
cd web && npm install && npm run dev
```

## What it does

| Requirement | Where |
|---|---|
| Care recipient, family members, tasks with due time and status | `db/schema.sql` |
| Create, list, update and complete tasks | `POST /tasks`, `GET /tasks`, `PATCH /tasks/{id}`, `POST /tasks/{id}/complete` |
| Today: done, due and overdue | `GET /today` (`api/app/today.py`) |
| Today screen for a phone: large text, one-tap Done that records who and when | `web/src/App.tsx`, `web/src/components/` |
| Streaming "Ask about today" | `GET /assistant/stream` (SSE, `api/app/assistant.py`), `web/src/components/AskToday.tsx` |
| Every AI interaction logged with question, context, answer and latency | `ai_interaction` table |
| One command to run | `docker-compose.yml` |
| Backend tests | `api/tests/` |
| Nice-to-have: two people marking the same task done at once | `POST /tasks/{id}/complete` + `test_only_one_of_many_simultaneous_completions_wins` |

## Design choices

**Overdue is calculated, never stored.** A task's status is only `pending` or `done`. Overdue means "pending and the due time has passed", worked out when `/today` is requested. If overdue were a stored status, something would have to change it at 8:01 pm with nobody touching the task.

**"Today" is the care recipient's day.** Each care recipient has a time zone (`Asia/Kolkata` for Mum). `/today` takes midnight to midnight in that zone, not the server's (Docker runs in UTC, where an Indian day starts at 5:30 am). All times are stored as `TIMESTAMPTZ`, and the API rejects any due time without a time zone (422), so "8 pm" can never be ambiguous.

**A missed task does not disappear at midnight.** `/today` also returns pending tasks from earlier days, shown as overdue with their date (in the UI and in the assistant's answer). A forgotten tablet silently dropping off the list is the worst outcome for a caregiver. Once someone finishes it, it moves to Done for the rest of the day, so the family can see who caught it.

**Completing a task is safe when two people tap at once.** `POST /tasks/{id}/complete` runs one `UPDATE ... WHERE id = $1 AND status = 'pending'`. Postgres locks the row, so the second update waits, re-checks the condition, matches nothing, and the API answers `409 Already done by Ravi`. The UI shows that message instead of an error. A test fires ten completions at once and checks that exactly one wins.

**The database guards "who and when".** A check constraint makes `status = 'done'` require both `completed_by` and `completed_at`. `PATCH` cannot change the status at all, so the only way to finish a task is the complete endpoint, which records the person and uses the database clock for the time.

**The assistant uses templates, not an LLM.** The brief says the streaming is the point. The answer is built from the same data as `/today`, using a few keyword intents ("missed", "who did", "what's left") and a summary otherwise. That keeps it fast, free, and impossible to make up a task that does not exist. It streams word by word over Server-Sent Events, which the browser supports natively with `EventSource`; the stream ends with a named `done` event so the browser does not reconnect.

**Each interaction is logged after the answer finishes.** The `ai_interaction` row stores the question, the exact snapshot of today's tasks used (as JSONB), the full answer and the latency in ms, measured from the request to the last word. That is what the team would need to review and improve the assistant later.

**No login: each phone remembers who is using it.** On first open you pick your name; it is kept in `localStorage` and sent as `completed_by`. Real authentication was more than the time budget allowed (see next steps).

**The browser only talks to Vite.** Vite proxies `/api/*` to FastAPI, so there is no CORS setup and the stream passes straight through. The screen refreshes `/today` every 30 seconds and after every action, so another family member's ticks appear and tasks move to overdue on their own.

## Assumptions

- One family per deployment: every task belongs to care recipient 1 (Mum).
- Tasks added in the UI are for today; the time you type is read in your phone's time zone, which is assumed to be the care recipient's. Times are always shown in the care recipient's time zone. The API accepts any date.
- Task types are medicine, appointment, check-in call and other.
- "Done" lists tasks due today that are completed, plus anything completed today, including tasks carried over from earlier days.

## What I would do next

- Recurring tasks (most medicines are daily), created from a schedule instead of by hand.
- Real login so each person is verified, and support for more than one family.
- Push updates to other phones over SSE instead of polling every 30 seconds.
- Use an LLM for the assistant, keeping the logged context and adding checks that every task it mentions exists.
- Log interactions even when the person closes the page mid-stream (today they are only logged once the answer completes).
- Database migrations (e.g. Alembic) instead of an init script that only runs on an empty volume.
- Serve the built frontend from nginx in production instead of Vite's dev server, and deploy it.
- Reminders when a task becomes overdue.

## AI tools used

I used Claude Code throughout.

- Backend, database and tests: built step by step with Claude Code. It explained each piece and helped write the code; I ran and tested every endpoint with curl, worked through the problems along the way (port clashes with my other projects, an unregistered router, pytest not finding the test file), checked my understanding of each step, and committed as I went.
- Frontend and Docker setup: I decided the approach (listed above) and Claude Code wrote the code, which I reviewed and tested in the browser.

## Time spent

About 6 hours.

## Project structure

```
api/          FastAPI app (app/) and pytest tests (tests/)
web/          React + TypeScript app (Vite)
db/           schema.sql and seed.sql, run once when the database is created
docker-compose.yml
```
