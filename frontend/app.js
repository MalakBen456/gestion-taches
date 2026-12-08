// URL relative : le navigateur appelle Nginx (port 8080),
// Nginx relaie /api/ vers le conteneur backend.
const API = "/api";

const LABELS = {
  a_faire: "À faire", en_cours: "En cours", terminee: "Terminée",
  basse: "Basse", moyenne: "Moyenne", haute: "Haute",
};

const form = document.getElementById("task-form");
const list = document.getElementById("task-list");
const filter = document.getElementById("filter");
const cancelBtn = document.getElementById("cancel-btn");
const fields = ["task-id", "title", "description", "status", "priority"]
  .reduce((acc, id) => ({ ...acc, [id]: document.getElementById(id) }), {});

// ------------------------------------------------------------- utilitaires

async function api(path, options = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || data.detail || `Erreur HTTP ${res.status}`);
  return data;
}

function toast(message, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = message;
  el.className = "toast" + (isError ? " error" : "");
  el.hidden = false;
  clearTimeout(el._timer);
  el._timer = setTimeout(() => (el.hidden = true), 2500);
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

// ------------------------------------------------------------- affichage (GET)

async function checkHealth() {
  const el = document.getElementById("health");
  try {
    const h = await api("/health");
    el.textContent = `API OK · MySQL ${h.mysql_version} · hôte DB : ${h.db_host}`;
    el.className = "health ok";
  } catch (e) {
    el.textContent = "API ou base de données injoignable";
    el.className = "health ko";
  }
}

async function loadTasks() {
  try {
    const query = filter.value ? `?status=${filter.value}` : "";
    const tasks = await api("/tasks" + query);
    document.getElementById("count").textContent = `(${tasks.length})`;
    if (tasks.length === 0) {
      list.innerHTML = '<li class="empty">Aucune tâche.</li>';
      return;
    }
    list.innerHTML = tasks.map((t) => `
      <li class="task ${t.status === "terminee" ? "done" : ""}">
        <div>
          <h3>${escapeHtml(t.title)}</h3>
          ${t.description ? `<p>${escapeHtml(t.description)}</p>` : ""}
          <span class="badge ${t.status}">${LABELS[t.status]}</span>
          <span class="badge ${t.priority}">Priorité ${LABELS[t.priority].toLowerCase()}</span>
        </div>
        <div class="buttons">
          ${t.status !== "terminee"
            ? `<button class="small secondary" data-action="done" data-id="${t.id}">✓ Terminer</button>` : ""}
          <button class="small secondary" data-action="edit" data-id="${t.id}">Modifier</button>
          <button class="small danger" data-action="delete" data-id="${t.id}">Supprimer</button>
        </div>
      </li>`).join("");
  } catch (e) {
    list.innerHTML = `<li class="empty">Erreur : ${escapeHtml(e.message)}</li>`;
  }
}

// ------------------------------------------------------------- formulaire

function resetForm() {
  form.reset();
  fields["task-id"].value = "";
  document.getElementById("form-title").textContent = "Nouvelle tâche";
  document.getElementById("submit-btn").textContent = "Ajouter";
  cancelBtn.hidden = true;
}

async function startEdit(id) {
  const t = await api(`/tasks/${id}`);
  fields["task-id"].value = t.id;
  fields.title.value = t.title;
  fields.description.value = t.description || "";
  fields.status.value = t.status;
  fields.priority.value = t.priority;
  document.getElementById("form-title").textContent = `Modifier la tâche #${t.id}`;
  document.getElementById("submit-btn").textContent = "Enregistrer";
  cancelBtn.hidden = false;
  fields.title.focus();
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const id = fields["task-id"].value;
  const payload = {
    title: fields.title.value,
    description: fields.description.value,
    status: fields.status.value,
    priority: fields.priority.value,
  };
  try {
    if (id) {
      await api(`/tasks/${id}`, { method: "PUT", body: JSON.stringify(payload) });   // PUT
      toast("Tâche modifiée");
    } else {
      await api("/tasks", { method: "POST", body: JSON.stringify(payload) });        // POST
      toast("Tâche ajoutée");
    }
    resetForm();
    loadTasks();
    checkHealth();
  } catch (err) {
    toast(err.message, true);
  }
});

cancelBtn.addEventListener("click", resetForm);
filter.addEventListener("change", loadTasks);

// Boutons de chaque tâche (délégation d'événements)
list.addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-action]");
  if (!btn) return;
  const id = btn.dataset.id;
  try {
    if (btn.dataset.action === "edit") {
      await startEdit(id);
    } else if (btn.dataset.action === "done") {
      await api(`/tasks/${id}`, { method: "PUT", body: JSON.stringify({ status: "terminee" }) });
      toast("Tâche terminée");
      loadTasks();
    } else if (btn.dataset.action === "delete") {
      if (!confirm("Supprimer cette tâche ?")) return;
      await api(`/tasks/${id}`, { method: "DELETE" });                                 // DELETE
      toast("Tâche supprimée");
      if (fields["task-id"].value === id) resetForm();
      loadTasks();
      checkHealth();
    }
  } catch (err) {
    toast(err.message, true);
  }
});

// Démarrage
checkHealth();
loadTasks();