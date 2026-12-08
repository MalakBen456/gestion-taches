# Image de base légère avec Python
FROM python:3.12-slim

# Bonnes pratiques Python dans un conteneur
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 1) On copie d'abord les dépendances : cette couche reste en cache
#    tant que requirements.txt ne change pas.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Puis le code source
COPY app.py .

# Utilisateur non-root (sécurité)
RUN useradd --create-home appuser
USER appuser

EXPOSE 5000

# Serveur de production gunicorn (2 workers) au lieu du serveur de dev Flask
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]