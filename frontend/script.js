const API_BASE = "http://localhost:8000/api/tasks";

let tasks = [];
let counter = 1;

const taskForm = document.getElementById("task-form");
const taskListEl = document.getElementById("task-list");
const bulkJsonEl = document.getElementById("bulk-json");
const loadJsonBtn = document.getElementById("load-json");
const strategySelect = document.getElementById("strategy");
const analyzeBtn = document.getElementById("analyze-btn");
const suggestBtn = document.getElementById("suggest-btn");
const resultsEl = document.getElementById("results");
const statusEl = document.getElementById("status");

function renderTasks() {
    if (!tasks.length) {
        taskListEl.classList.add("empty");
        taskListEl.innerHTML = "<p>No tasks added yet.</p>";
        return;
    }
    taskListEl.classList.remove("empty");
    taskListEl.innerHTML = "";
    tasks.forEach((t) => {
        const div = document.createElement("div");
        div.className = "task-pill";
        const left = document.createElement("span");
        left.textContent = `${t.id}: ${t.title}`;
        const meta = document.createElement("small");
        meta.textContent = `due=${t.due_date || "N/A"}, hours=${t.estimated_hours ?? "N/A"}, imp=${t.importance ?? "N/A"}`;
        left.appendChild(meta);

        const removeBtn = document.createElement("button");
        removeBtn.className = "remove-btn";
        removeBtn.textContent = "×";
        removeBtn.onclick = () => {
            tasks = tasks.filter((x) => x.id !== t.id);
            renderTasks();
        };

        div.appendChild(left);
        div.appendChild(removeBtn);
        taskListEl.appendChild(div);
    });
}

taskForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const title = document.getElementById("title").value.trim();
    const dueDate = document.getElementById("due_date").value;
    const estimatedHoursRaw = document.getElementById("estimated_hours").value;
    const importanceRaw = document.getElementById("importance").value;
    const depsRaw = document.getElementById("dependencies").value.trim();

    if (!title) {
        setStatus("Title is required.", true);
        return;
    }

    const task = {
        id: `t${counter++}`,
        title,
        due_date: dueDate || null,
        estimated_hours: estimatedHoursRaw ? Number(estimatedHoursRaw) : null,
        importance: importanceRaw ? Number(importanceRaw) : null,
        dependencies: depsRaw ? depsRaw.split(",").map((s) => s.trim()).filter(Boolean) : [],
    };

    tasks.push(task);
    taskForm.reset();
    document.getElementById("importance").value = 5;
    setStatus("");
    renderTasks();
});

loadJsonBtn.addEventListener("click", () => {
    const raw = bulkJsonEl.value.trim();
    if (!raw) {
        setStatus("Please paste a JSON array first.", true);
        return;
    }
    try {
        const parsed = JSON.parse(raw);
        if (!Array.isArray(parsed)) {
            throw new Error("JSON must be an array of tasks.");
        }
        tasks = parsed.map((t, idx) => ({
            id: t.id || `t${idx + 1}`,
            title: t.title || `Untitled ${idx + 1}`,
            due_date: t.due_date || null,
            estimated_hours: t.estimated_hours ?? null,
            importance: t.importance ?? null,
            dependencies: t.dependencies || [],
        }));
        counter = tasks.length + 1;
        renderTasks();
        setStatus(`Loaded ${tasks.length} tasks from JSON.`, false);
    } catch (err) {
        console.error(err);
        setStatus("Invalid JSON: " + err.message, true);
    }
});

function setStatus(message, isError = false) {
    statusEl.textContent = message;
    statusEl.className = "status";
    if (!message) return;
    statusEl.classList.add(isError ? "error" : "ok");
}

async function callApi(path, body) {
    setStatus("Contacting backend...", false);
    try {
        const res = await fetch(`${API_BASE}/${path}`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(body),
        });
        const data = await res.json();
        if (!res.ok) {
            throw new Error(data.detail || "Unexpected error from backend.");
        }
        return data;
    } catch (err) {
        console.error(err);
        setStatus(err.message, true);
        throw err;
    }
}

function renderResults(data, limit = null) {
    resultsEl.innerHTML = "";
    if (!data || !data.tasks || !data.tasks.length) {
        resultsEl.innerHTML = "<p>No results.</p>";
        return;
    }
    const tasksToRender = limit ? data.tasks.slice(0, limit) : data.tasks;
    tasksToRender.forEach((t, idx) => {
        const wrapper = document.createElement("div");
        wrapper.className = "result-item";

        const header = document.createElement("div");
        header.className = "result-header";

        const title = document.createElement("div");
        title.className = "result-title";
        title.textContent = `${idx + 1}. ${t.title}`;

        const right = document.createElement("div");

        const tag = document.createElement("span");
        tag.className = "priority-tag " +
            (t.priority_band === "High"
                ? "priority-high"
                : t.priority_band === "Medium"
                ? "priority-medium"
                : "priority-low");
        tag.textContent = `${t.priority_band} • ${t.score.toFixed(2)}`;

        right.appendChild(tag);
        header.appendChild(title);
        header.appendChild(right);

        const meta = document.createElement("div");
        meta.className = "result-meta";
        meta.textContent = `Due: ${t.due_date || "N/A"} • Hours: ${
            t.estimated_hours ?? "N/A"
        } • Importance: ${t.importance ?? "N/A"}`;

        const explanation = document.createElement("div");
        explanation.className = "result-explanation";
        explanation.textContent = t.explanation;

        wrapper.appendChild(header);
        wrapper.appendChild(meta);
        wrapper.appendChild(explanation);

        resultsEl.appendChild(wrapper);
    });
}

analyzeBtn.addEventListener("click", async () => {
    if (!tasks.length) {
        setStatus("Please add at least one task.", true);
        return;
    }
    const strategy = strategySelect.value;
    try {
        const data = await callApi("analyze/", { strategy, tasks });
        renderResults(data, null);
        setStatus(`Analyzed ${data.tasks.length} tasks using '${strategy}'.`, false);
    } catch {
        // handled in callApi
    }
});

suggestBtn.addEventListener("click", async () => {
    if (!tasks.length) {
        setStatus("Please add at least one task.", true);
        return;
    }
    const strategy = strategySelect.value;
    try {
        const data = await callApi("suggest/", { strategy, tasks });
        renderResults(data, 3);
        setStatus(`Showing top ${data.tasks.length} suggested tasks.`, false);
    } catch {
        // handled in callApi
    }
});

renderTasks();