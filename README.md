# Event Ticket Booking System — Incubyte TDD Kata

## Stack
FastAPI, SQLAlchemy, SQLite, JWT, React, Tailwind CSS, Pytest.

## Backend setup
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
API docs: http://127.0.0.1:8000/docs

## Tests
pytest -q

## API
Auth: register and login. Events: list/search/create/update/delete/add seats. Bookings: book, view own bookings, cancel own booking.

## My AI Usage
I used ChatGPT as an AI assistant to help plan the project structure, review API design, identify business-rule edge cases, and draft initial test scenarios and documentation. I reviewed, adapted, and tested the generated suggestions rather than treating them as automatically correct. AI helped accelerate exploration and boilerplate work; responsibility for understanding the architecture, validating behavior, and ensuring correctness remained mine. I retained the prompts and documented AI-assisted commits as required by the assessment.

## Important next steps
- Replace the development JWT secret with an environment variable.
- Add tests for event-code uniqueness, booking boundaries, cancellation ownership, and seat restoration.
- Add React/Tailwind frontend and screenshots.
- Keep all assessment work in a new repository and preserve honest TDD commit history.
