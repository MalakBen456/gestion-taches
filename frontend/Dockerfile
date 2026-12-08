# Image officielle Nginx (version légère alpine)
FROM nginx:1.27-alpine

# Remplace la configuration par défaut par la nôtre (fichiers statiques + proxy /api)
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copie des fichiers HTML / CSS / JavaScript dans l'image
COPY index.html style.css app.js /usr/share/nginx/html/

EXPOSE 80