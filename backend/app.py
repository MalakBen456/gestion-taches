"""
API REST - Gestion des tâches
Flask + MySQL 8.0

Endpoints :
    GET    /api/health          -> état de l'API et de la connexion MySQL
    GET    /api/tasks           -> liste des tâches (filtre optionnel ?status=...)
    GET    /api/tasks/<id>      -> une tâche
    POST   /api/tasks           -> créer une tâche
    PUT    /api/tasks/<id>      -> modifier une tâche
    DELETE /api/tasks/<id>      -> supprimer une tâche
"""
import os
import time

import mysql.connector
from flask import Flask, jsonify, request

app = Flask(__name__)

# Configuration lue depuis les variables d'environnement (définies dans compose.yaml).
# DB_HOST vaut "db" : c'est le NOM DU SERVICE dans compose.yaml, résolu par le DNS
# interne du réseau Docker Compose (et non "localhost").
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "db"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "taskuser"),
    "password": os.getenv("DB_PASSWORD", "taskpass"),
    "database": os.getenv("DB_NAME", "taskdb"),
}

STATUSES = {"a_faire", "en_cours", "terminee"}
PRIORITIES = {"basse", "moyenne", "haute"}


def get_connection(retries=10, delay=3):
    """Ouvre une connexion MySQL, avec quelques essais si la base démarre encore."""
    last_error = None
    for _ in range(retries):
        try:
            return mysql.connector.connect(**DB_CONFIG)
        except mysql.connector.Error as err:
            last_error = err
            time.sleep(delay)
    raise last_error


def query(sql, params=None, fetchone=False, fetchall=False, commit=False):
    """Petit utilitaire pour exécuter une requête et fermer proprement la connexion."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params or ())
        result = None
        if fetchone:
            result = cur.fetchone()
        elif fetchall:
            result = cur.fetchall()
        if commit:
            conn.commit()
            result = {"lastrowid": cur.lastrowid, "rowcount": cur.rowcount}
        cur.close()
        return result
    finally:
        conn.close()


def serialize(task):
    """Convertit les dates en texte pour le JSON."""
    if task is None:
        return None
    for key in ("created_at", "updated_at"):
        if task.get(key) is not None:
            task[key] = task[key].isoformat()
    return task


def validate(data, partial=False):
    """Vérifie les champs envoyés. Retourne un message d'erreur ou None."""
    if not isinstance(data, dict):
        return "Le corps de la requête doit être un objet JSON."
    if not partial or "title" in data:
        title = (data.get("title") or "").strip()
        if not title:
            return "Le champ 'title' est obligatoire."
        if len(title) > 150:
            return "Le titre ne doit pas dépasser 150 caractères."
    if "status" in data and data["status"] not in STATUSES:
        return f"'status' doit valoir : {', '.join(sorted(STATUSES))}."
    if "priority" in data and data["priority"] not in PRIORITIES:
        return f"'priority' doit valoir : {', '.join(sorted(PRIORITIES))}."
    return None


# ---------------------------------------------------------------- routes


@app.get("/api/health")
def health():
    """Prouve la communication Backend -> MySQL."""
    try:
        row = query("SELECT VERSION() AS version, COUNT(*) AS total FROM tasks", fetchone=True)
        return jsonify(
            status="ok",
            database="connectée",
            db_host=DB_CONFIG["host"],
            mysql_version=row["version"],
            total_tasks=row["total"],
            backend_container=os.uname().nodename,
        )
    except Exception as err:  # noqa: BLE001
        return jsonify(status="error", database="injoignable", detail=str(err)), 503


@app.get("/api/tasks")
def list_tasks():
    status = request.args.get("status")
    if status:
        if status not in STATUSES:
            return jsonify(error="Statut inconnu."), 400
        rows = query(
            "SELECT * FROM tasks WHERE status = %s ORDER BY created_at DESC, id DESC",
            (status,),
            fetchall=True,
        )
    else:
        rows = query("SELECT * FROM tasks ORDER BY created_at DESC, id DESC", fetchall=True)
    return jsonify([serialize(r) for r in rows])


@app.get("/api/tasks/<int:task_id>")
def get_task(task_id):
    task = query("SELECT * FROM tasks WHERE id = %s", (task_id,), fetchone=True)
    if task is None:
        return jsonify(error="Tâche introuvable."), 404
    return jsonify(serialize(task))


@app.post("/api/tasks")
def create_task():
    data = request.get_json(silent=True)
    error = validate(data)
    if error:
        return jsonify(error=error), 400
    res = query(
        "INSERT INTO tasks (title, description, status, priority) VALUES (%s, %s, %s, %s)",
        (
            data["title"].strip(),
            (data.get("description") or "").strip(),
            data.get("status", "a_faire"),
            data.get("priority", "moyenne"),
        ),
        commit=True,
    )
    task = query("SELECT * FROM tasks WHERE id = %s", (res["lastrowid"],), fetchone=True)
    return jsonify(serialize(task)), 201


@app.put("/api/tasks/<int:task_id>")
def update_task(task_id):
    if query("SELECT id FROM tasks WHERE id = %s", (task_id,), fetchone=True) is None:
        return jsonify(error="Tâche introuvable."), 404
    data = request.get_json(silent=True)
    error = validate(data, partial=True)
    if error:
        return jsonify(error=error), 400

    fields, values = [], []
    for field in ("title", "description", "status", "priority"):
        if field in data:
            value = data[field]
            fields.append(f"{field} = %s")
            values.append(value.strip() if isinstance(value, str) else value)
    if not fields:
        return jsonify(error="Aucun champ à modifier."), 400

    values.append(task_id)
    query(f"UPDATE tasks SET {', '.join(fields)} WHERE id = %s", tuple(values), commit=True)
    task = query("SELECT * FROM tasks WHERE id = %s", (task_id,), fetchone=True)
    return jsonify(serialize(task))


@app.delete("/api/tasks/<int:task_id>")
def delete_task(task_id):
    res = query("DELETE FROM tasks WHERE id = %s", (task_id,), commit=True)
    if res["rowcount"] == 0:
        return jsonify(error="Tâche introuvable."), 404
    return jsonify(message=f"Tâche {task_id} supprimée.")


if __name__ == "__main__":
    # Mode développement uniquement ; dans le conteneur on utilise gunicorn.
    app.run(host="0.0.0.0", port=5000, debug=True)