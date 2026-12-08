# Projet 1 : Application Web multi-conteneurs avec Docker Compose

**Sujet choisi : Gestion des tâches**

Application Web permettant d'afficher, ajouter, modifier et supprimer des tâches.
Une tâche possède un titre, une description, un statut (à faire / en cours / terminée)
et une priorité (basse / moyenne / haute).

L'application est composée de **trois conteneurs** déployés avec **Docker Compose** :
un frontend Nginx, un backend Python/Flask (API REST) et une base de données MySQL 8.0.

---

## 1. Architecture

| Service    | Technologie         | Rôle                                                      | Port sur l'hôte |
|------------|---------------------|-----------------------------------------------------------|-----------------|
| `frontend` | Nginx 1.27 (alpine) | Sert la page HTML/CSS/JS et relaie `/api` vers le backend  | 8083            |
| `backend`  | Python 3.12 + Flask | API REST (GET, POST, PUT, DELETE), servie par gunicorn     | 5000            |
| `db`       | MySQL 8.0           | Stocke les tâches dans le volume `mysql-data`              | aucun (interne) |

```
Navigateur ──► http://localhost:8083 ──► [frontend : Nginx]
                                              │  /api/*  →  http://backend:5000
                                              ▼
                                         [backend : Flask]
                                              │  DB_HOST=db, port 3306
                                              ▼
                                         [db : MySQL 8.0] ── volume mysql-data

          Réseau bridge « gestion-taches_default » créé automatiquement par Docker Compose
```

**Rôle de Nginx.** Nginx a deux rôles :

- il sert les fichiers statiques (HTML, CSS, JS) ;
- il sert de relais vers le backend : toute requête `/api/...` est transmise au conteneur `backend`.

Le navigateur n'utilise donc qu'une seule adresse (`localhost:8081`), ce qui évite les problèmes de CORS.
Seul le frontend est exposé, comme dans une architecture de production.

---

## 2. Arborescence du projet

```
gestion-taches/
├── compose.yaml
├── README.md
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── index.html
│   ├── style.css
│   └── app.js
├── backend/
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt
│   └── app.py
├── database/
│   └── init.sql
└── captures/
```

| Fichier                 | Description                                                         |
|-------------------------|---------------------------------------------------------------------|
| `compose.yaml`          | Définit les 3 services, le volume et les dépendances                |
| `frontend/Dockerfile`   | Image basée sur `nginx:1.27-alpine`, copie la config et les fichiers web |
| `frontend/nginx.conf`   | Fichiers statiques + reverse proxy `/api` → `backend:5000`          |
| `backend/Dockerfile`    | Image basée sur `python:3.12-slim`, installe Flask et lance gunicorn |
| `backend/app.py`        | API REST Flask connectée à MySQL                                    |
| `database/init.sql`     | Crée la table `tasks`            |

---

## 3. API REST

| Méthode | URL               | Description                                        |
|---------|-------------------|----------------------------------------------------|
| GET     | `/api/health`     | Vérifie l'API et la connexion à MySQL              |
| GET     | `/api/tasks`      | Liste des tâches  |
| GET     | `/api/tasks/<id>` | Détail d'une tâche                                 |
| POST    | `/api/tasks`      | Crée une tâche                                     |
| PUT     | `/api/tasks/<id>` | Modifie une tâche                                  |
| DELETE  | `/api/tasks/<id>` | Supprime une tâche                                 |

Exemple de corps JSON pour `POST` :

```json
{ "title": "Préparer la soutenance", "description": "Slides + démo", "status": "a_faire", "priority": "haute" }
```

Codes de retour : `200` OK, `201` créé, `400` données invalides, `404` introuvable, `503` base injoignable.

---

## 4. Démarrage

Prérequis : Docker Desktop (ou Docker Engine) avec Docker Compose v2.

```bash
docker compose up -d --build
docker compose ps

```
![Build](captures/build1.png)
![Build](captures/build2.png)
![Build](captures/build3.png)

![Services démarrés](captures/ps.png)

Puis ouvrir **http://localhost:8083** dans le navigateur.

`docker compose up -d --build` construit les images `frontend` et `backend`, télécharge `mysql:8.0`
et démarre les trois conteneurs en arrière-plan. `docker compose ps` montre les trois services `Up`
et la base `healthy`. Le backend ne démarre qu'une fois MySQL prêt, grâce à `depends_on` avec
`condition: service_healthy`.

---

## 5. Tests de l'application

### Affichage des données (GET)

![Affichage](captures/affichage.png)

À l'ouverture de la page, le frontend appelle `GET /api/tasks` et affiche les tâches stockées dans MySQL.

### Ajout (POST)

![Ajout](captures/ajout.png)

Le formulaire envoie `POST /api/tasks`. La nouvelle tâche est enregistrée dans MySQL et apparaît dans la liste.

### Modification (PUT)

![Modification](captures/modifier.png)

Le bouton *Modifier* (ou *Terminer*) envoie `PUT /api/tasks/<id>`. Le statut ou les champs sont mis à jour.

### Suppression (DELETE)

![Suppression](captures/delete.png)

Le bouton *Supprimer* envoie `DELETE /api/tasks/<id>`. La tâche est retirée de la base.

### Communication Backend → MySQL

![Health](captures/health.png)

La route `/api/health` exécute une requête sur MySQL et renvoie sa version. Le badge vert en haut
de la page affiche « hôte DB : db », ce qui prouve que le backend communique avec la base.

---

## 6. Réseau (étape 7)

```bash
docker network ls
docker network inspect gestion-taches_default
```

![Réseau](captures/ls_11.png)
![Réseau](captures/inspect_11.png)

Docker Compose crée automatiquement le réseau `gestion-taches_default` et y connecte les trois conteneurs.
Chaque service est joignable par son **nom** grâce au DNS interne de Docker :

- le frontend contacte le backend via `proxy_pass http://backend:5000` (fichier `nginx.conf`) ;
- le backend contacte la base via `DB_HOST=db` (fichier `compose.yaml`).

On utilise `db` et non `localhost` : dans un conteneur, `localhost` désigne le conteneur lui-même.

---

## 7. Volume (étape 8)

```bash
docker volume ls
```

![Volume](captures/v_ls_11.png)

Le volume nommé `mysql-data` est monté sur `/var/lib/mysql`, le dossier où MySQL écrit ses données.
Les données sont ainsi stockées en dehors du conteneur.

---

## 8. Commandes Docker (étape 11)

```bash
docker compose ps
docker compose logs backend
docker compose exec db mysql -u root -prootpass
docker network ls
docker network inspect gestion-taches_default
docker volume ls
```

![Logs](captures/logs_11.png)
![Logs](captures/logs_11_2.png)

![Exec](captures/exec_11.png)
![Exec](captures/exec_11_3.png)

`docker compose logs backend` affiche les requêtes reçues par l'API. `docker compose exec` permet
d'exécuter une commande dans un conteneur, par exemple ouvrir la console MySQL pour vérifier le
contenu de la table `tasks`.

---

## 9. Persistance (étape 12)

### Test 1 : `docker compose down` puis `up`

```bash
docker compose down
docker compose up -d
```

![Persistance](captures/test1.png)

![Persistance](captures/down.png)

![Persistance](captures/ps_12.png)

![Persistance](captures/v_ls_12.png)

![Persistance](captures/build_12.png)

![Persistance](captures/test1_persiste.png)


Après avoir ajouté une tâche, puis supprimé et recréé les conteneurs, la tâche est **toujours présente**.

### Test 2 : `docker compose down -v` puis `up`

```bash
docker compose down -v
docker compose up -d
```

![Down -v](captures/down-v.png)

![Down -v](captures/v_ls_12_2.png)

![Down -v](captures/build_12_v.png)

![Down -v](captures/test2.png)


Les tâches ajoutées ont **disparu**. 

### Explication

Les données de MySQL sont écrites dans `/var/lib/mysql`, qui est monté sur le volume nommé `mysql-data`.
Un volume a un cycle de vie **indépendant** de celui des conteneurs :

- `docker compose down` supprime les conteneurs et le réseau, mais **conserve les volumes**.
  Le nouveau conteneur `db` retrouve donc ses fichiers et les données sont toujours là.
- `docker compose down -v` (`--volumes`) supprime **aussi les volumes nommés** déclarés dans `compose.yaml`.
  Les fichiers de MySQL sont effacés.
- Au redémarrage, le volume est neuf et vide. MySQL réinitialise la base et exécute de nouveau
  `database/init.sql`, d'où le retour des seules tâches de démonstration.

---

## 10. Conclusion

Ce projet met en œuvre une application Web en trois couches, chacune isolée dans son conteneur :

- deux images personnalisées construites avec des Dockerfiles (frontend et backend) ;
- une image officielle (MySQL 8.0) ;
- une orchestration complète avec Docker Compose : build, image, ports, environment, depends_on, volumes et healthcheck ;
- une communication par le réseau interne de Docker Compose ;
- des données persistantes grâce à un volume nommé.
