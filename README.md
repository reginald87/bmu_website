# BMU Web Application

BMU website and portals (Django + Django Ninja backend, React/Vite frontend).

## Backend (VPS)

Run the backend from the `bmu-backend` directory.

```bash
cd bmu-backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env (SECRET_KEY, DEBUG=False, ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS, DB/Redis settings)

python manage.py migrate
python manage.py collectstatic --noinput
daphne -p 8000 bmu_backend.asgi:application
```

Notes:
- The backend runs as an ASGI app (`bmu_backend.asgi:application`) with Daphne to support WebSockets/chat.
- Ensure your reverse proxy forwards HTTP and WebSocket traffic to port `8000` (including `/ws/`).
- Update `.env` for production before starting the service.

## Frontend

```bash
cd bmu-frontend
npm ci
npm run build
```

The production build is generated in `bmu-frontend/dist/`.

## More Deployment Details

See `DEPLOY.md` for the full cPanel/VPS deployment guide.
