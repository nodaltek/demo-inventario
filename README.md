# Demo Inventario

Control de inventario de ejemplo: captura de entradas y salidas, reporte en CSV y aviso
automático de stock bajo. Todos los datos son ficticios.

![Panel](docs/panel.png)

## Stack

Django REST · React + TypeScript · PostgreSQL · Docker · GitHub Actions

## Levantarlo

```bash
cp .env.example .env
for v in SECRET_KEY POSTGRES_PASSWORD DEMO_PASSWORD; do sed -i.bak "s/^$v=$/$v=$(openssl rand -hex 24)/" .env; done && rm .env.bak
docker compose up --build -d
grep DEMO_PASSWORD .env
```

Abre http://localhost:8000 y entra con el usuario `demo` y la contraseña del último comando.

## Desarrollo sin Docker (SQLite)

Terminal 1:

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
export DEBUG=1 DEMO_PASSWORD=cambia-esto
python manage.py migrate && python manage.py seed_demo && python manage.py runserver
```

Terminal 2:

```bash
cd frontend && npm ci && npm run dev
```

## Pruebas

```bash
cd backend && DEBUG=1 python manage.py test
```

## Aviso automático

Cuando un producto llega a su mínimo se abre una alerta, que se cierra al reabastecer.
Si defines `ALERTA_WEBHOOK_URL`, también se envía un `POST {"text": "..."}` (formato
compatible con los webhooks entrantes de Slack).

## Decisiones

- El stock solo cambia con movimientos, así queda historial de quién hizo qué.
- `select_for_update` evita stock negativo con salidas simultáneas en PostgreSQL.
- El CSV neutraliza fórmulas y el login limita intentos.

## Pendiente antes de producción

- HTTPS con un proxy inverso y expiración de tokens.
- Caché compartida (Redis): el límite de intentos se cuenta por proceso.
- Enviar el webhook desde una cola, con reintentos.
- Paginación de productos.
