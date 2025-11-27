# Smart Task Analyzer – Singularium Internship Assignment

This repository contains a minimal but complete implementation of the **Smart Task Analyzer**
described in the Singularium Software Development Intern assessment.

The goal of the application is to **score and prioritize tasks** based on multiple factors:
urgency, importance, effort, and dependencies.


## 1. Tech Stack

- Python 3.8+
- Django 4.x
- Django REST Framework
- SQLite (default Django DB)
- Frontend: HTML, CSS, Vanilla JavaScript


## 2. Project Structure

```
task-analyzer/
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── task_analyzer/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   └── tasks/
│       ├── __init__.py
│       ├── apps.py
│       ├── models.py
│       ├── scoring.py
│       ├── serializers.py
│       ├── urls.py
│       ├── views.py
│       └── tests.py
└── frontend/
    ├── index.html
    ├── styles.css
    └── script.js
```


## 3. Setup Instructions

1. Create and activate a virtual environment:

   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run database migrations (for the `Task` model and admin):

   ```bash
   python manage.py migrate
   ```

4. Run the development server:

   ```bash
   python manage.py runserver
   ```

   The API will be available at: `http://127.0.0.1:8000/api/tasks/`

5. Open the frontend:

   - Simply open `frontend/index.html` in your browser **OR**
   - Serve it from any simple static file server if needed.

   The frontend is configured to talk to `http://127.0.0.1:8000/api/tasks/...` by default.


## 4. API Overview

### 4.1 `POST /api/tasks/analyze/`

**Request body:**

```json
{
  "strategy": "smart_balance",
  "tasks": [
    {
      "id": "t1",
      "title": "Fix login bug",
      "due_date": "2025-11-30",
      "estimated_hours": 3,
      "importance": 8,
      "dependencies": []
    }
  ]
}
```

- `strategy` (optional): one of
  - `"smart_balance"` (default)
  - `"fastest_wins"`
  - `"high_impact"`
  - `"deadline_driven"`

**Response:**

```json
{
  "meta": {
    "strategy": "smart_balance",
    "today": "2025-11-27",
    "cycle_nodes": []
  },
  "tasks": [
    {
      "id": "t1",
      "title": "Fix login bug",
      "due_date": "2025-11-30",
      "estimated_hours": 3.0,
      "importance": 8,
      "dependencies": [],
      "score": 0.82,
      "priority_band": "High",
      "explanation": "..."
    }
  ]
}
```

Each task is enriched with:

- `score`: final numeric priority score
- `priority_band`: `"High" | "Medium" | "Low"`
- `explanation`: human-readable breakdown
- `warnings`: (optional) e.g., circular dependencies

### 4.2 `POST /api/tasks/suggest/`

For convenience, `suggest/` reuses the same request shape as `analyze/` and returns
only the **top 3** tasks:

```json
{
  "strategy": "smart_balance",
  "tasks": [ ... ]
}
```

**Response:**

```json
{
  "meta": {
    "strategy": "smart_balance",
    "today": "2025-11-27",
    "cycle_nodes": [],
    "suggested_count": 3
  },
  "tasks": [ ...top 3 tasks... ]
}
```

> Note: The original instructions specify `GET /api/tasks/suggest/`. In this implementation
> I keep the endpoint path but accept `POST` with a JSON body for practicality.
> A bare `GET` returns a helpful 400 with an example payload and explanation.


## 5. Priority Scoring Algorithm (300–500 words)

The core of the assignment is implemented in `tasks/scoring.py`. The algorithm combines
four main factors: **urgency**, **importance**, **effort**, and **dependency impact**.

1. **Urgency** – calculated from the task's due date relative to *today*.
   Tasks that are **overdue** are given the highest urgency score (`1.0`), tasks due today
   or tomorrow score slightly lower, and tasks further away are gradually down‑weighted.
   This ensures that deadlines are always visible in the final ranking.

2. **Importance** – taken from a 1–10 user rating and normalized to `0.1–1.0`.
   This represents how impactful a task is from a business or user perspective.
   High-importance tasks get a larger weight in the final score, especially in the
   `high_impact` strategy.

3. **Effort** – “quick wins” are modeled by giving small estimated hour values a higher
   score. The effort function maps approximately `0–16` hours onto a `1.0–0.1` range,
   so 1–2 hour tasks are attractive in the `fastest_wins` mode while still contributing
   meaningfully in the balanced mode.

4. **Dependencies** – a lightweight dependency graph is built based on the `dependencies`
   list provided in each task. For each task we count how many **other** tasks depend on it
   (directly). This count is normalized to `[0,1]` and used as a “dependency impact” score.
   Tasks that block many others are nudged upwards in the sorting, reflecting that
   completing them may unlock several follow-up tasks.

On top of these components we provide four strategies:

- `smart_balance` – default; combines urgency (0.4), importance (0.3),
  effort (0.2) and dependency impact (0.1).
- `fastest_wins` – leans heavily on effort, ideal when you want to clear many
  small tasks quickly.
- `high_impact` – gives maximum weight to importance while still considering
  urgency and dependency impact.
- `deadline_driven` – emphasizes due dates for situations where deadlines dominate.

Circular dependencies are detected via a simple DFS on the dependency graph.
Tasks participating in a cycle are annotated with a warning and listed in the
response metadata; they are still scored but highlighted for manual review.

Overall, this approach is intentionally transparent: each factor has a clear
interpretation and the explanation string shows exactly how the score was formed.


## 6. Design Decisions & Trade-offs

- Kept the backend **stateless** with respect to task data – each request contains
  the full list of tasks. This simplifies the assignment and removes the need
  for authentication or multi-user storage.
- Chose Django REST Framework to get validation, error handling and browsable
  APIs for free.
- Dependencies are treated as **direct** blockers only; this keeps the complexity
  low while still surfacing “hub” tasks that many others depend on.
- The frontend is intentionally lightweight, using plain HTML/CSS/JS so the focus
  stays on the algorithm and API contract.


## 7. Running Unit Tests

From the `backend` directory, run:

```bash
python manage.py test
```

This executes the tests in `tasks/tests.py`, which cover:

- Smart Balance favoring urgent + important tasks
- Fastest Wins favoring low-effort tasks
- Detection and annotation of circular dependencies


## 8. Bonus & Future Improvements

Implemented:

- Circular dependency detection and warnings
- Basic unit tests for the scoring algorithm

With more time, I would add:

- An Eisenhower matrix visualization on the frontend
- A small feedback loop to learn from “Was this suggestion helpful?” responses
- Optional per-user weighting preferences persisted in a database
- A simple dependency graph visualizer (e.g., using SVG or a JS graph library).


<img width="1596" height="927" alt="image" src="https://github.com/user-attachments/assets/810b6e1d-e4c1-4ac5-809e-81b8e45a8cf3" />
