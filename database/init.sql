-- Script d'initialisation de la base MySQL
-- Exécuté automatiquement au PREMIER démarrage du conteneur db
-- (quand le volume mysql-data est vide).

CREATE DATABASE IF NOT EXISTS taskdb
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE taskdb;

CREATE TABLE IF NOT EXISTS tasks (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    title       VARCHAR(150) NOT NULL,
    description TEXT,
    status      ENUM('a_faire', 'en_cours', 'terminee') NOT NULL DEFAULT 'a_faire',
    priority    ENUM('basse', 'moyenne', 'haute') NOT NULL DEFAULT 'moyenne',
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
