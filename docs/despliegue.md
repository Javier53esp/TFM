# Despliegue en un servidor (acceso por internet)

Esta guía publica la aplicación en un servidor virtual (VPS) para que otra persona la use solo con una dirección web, un usuario y una contraseña. Es lo que se hizo para la entrega del TFM con **Hetzner Cloud**; vale cualquier proveedor que dé un servidor Ubuntu con IP pública.

GitHub Pages o Vercel no sirven: solo alojan webs estáticas, y esta aplicación necesita también el backend, PostgreSQL con pgvector, almacenamiento de documentos y el modelo de embeddings.

> **Importante (repositorio público).** Nunca escribas en el repositorio la IP del servidor, contraseñas ni la clave de la API. Todo eso va solo en el servidor (`.env`) y en tu gestor de contraseñas.

## Qué se necesita

- Un servidor **Ubuntu 24.04, x86, con 4 GB de RAM** (estimación; con 2 GB puede quedarse corto). En Hetzner, el tipo CX23 cuesta unos 7 € al mes con IPv4.
- Un **firewall** que solo permita la entrada por TCP **22** (SSH), **80** y **443** (web).
- Tu clave de la API de Anthropic (`LLM_API_KEY`). Conviene poner un límite de gasto en la consola de Anthropic.
- Sin dominio propio: se puede usar `IP-con-guiones.sslip.io` (por ejemplo, la IP `1.2.3.4` da `1-2-3-4.sslip.io`).

## Primera instalación

En tu PC (PowerShell), entra en el servidor. Hetzner envía la contraseña de `root` por correo y pide cambiarla al entrar:

```powershell
ssh root@IP_DEL_SERVIDOR
```

Ya dentro del servidor:

```bash
curl -fsSL https://get.docker.com | sh
apt install -y git
git clone https://github.com/Javier53esp/TFM.git
cd TFM
cp .env.example .env
openssl rand -base64 48        # copia el resultado: es el JWT_SECRET
nano .env
```

En `.env` rellena `POSTGRES_PASSWORD` (nueva), `LLM_API_KEY`, `JWT_SECRET`, `ADMIN_EMAIL` y `ADMIN_PASSWORD` (10 caracteres o más). Guarda con Ctrl+O, Enter, y sal con Ctrl+X. Después:

```bash
docker compose --profile app up -d --build
docker compose ps              # tfm-backend debe aparecer como "healthy"
```

### HTTPS con Caddy

Caddy pide y renueva solo el certificado. Sustituye el nombre por el tuyo:

```bash
apt install -y caddy
printf 'IP-CON-GUIONES.sslip.io {\n  reverse_proxy localhost:8080\n}\n' > /etc/caddy/Caddyfile
systemctl reload caddy
```

Abre `https://IP-CON-GUIONES.sslip.io` e inicia sesión con el administrador del `.env`.

### Usuario para otra persona

```bash
cd ~/TFM
docker compose exec backend python -m app.create_user correo@ejemplo.com --name "Nombre" --role user
```

Pide la contraseña por teclado. Entrega la dirección, el correo y la contraseña por un canal privado.

### Datos de demostración (opcional)

La imagen del backend no incluye `data/demo`, así que se cargan desde un equipo que tenga el repositorio y el entorno de `backend` (README, sección 3.3), apuntando a la dirección pública:

```powershell
cd backend
.venv\Scripts\Activate.ps1
python -m app.ai.load_demo https://IP-CON-GUIONES.sslip.io/api
```

## Actualizar la aplicación tras un cambio

El servidor **no lee GitHub en directo**: ejecuta la copia del código que descargó con `git clone` y construyó en Docker. Para que un cambio llegue a la web:

1. En tu PC: haz el cambio, súbelo a GitHub y fusiónlo en `main`.
2. Entra en el servidor: `ssh root@IP_DEL_SERVIDOR`.
3. Ejecuta:

```bash
cd ~/TFM
git pull
docker compose --profile app up -d --build
```

Los datos (usuarios, oportunidades, documentos) se conservan, porque viven en volúmenes de Docker. La base de datos del servidor y la de tu PC son **independientes**.

Si un cambio añade columnas o tablas a una base ya existente, no hay migraciones: hay que añadir la columna a mano en el servidor (ver `docs/arquitectura.md`) o recrear la base, lo que borra los datos.

## Operación diaria

| Qué | Comando (en `~/TFM`) |
|---|---|
| Ver estado | `docker compose ps` |
| Ver registros del backend | `docker compose logs --tail 50 backend` |
| Parar (los datos se conservan) | `docker compose --profile app down` |
| Volver a arrancar | `docker compose --profile app up -d` |

## Coste y baja del servidor

En Hetzner se factura por horas hasta un tope mensual, y **un servidor apagado sigue cobrándose**. Solo borrarlo detiene el gasto (Servers, el servidor, Delete). Un snapshot previo permite recrearlo, pero la IP cambiaría y habría que ajustar el nombre de la web en `/etc/caddy/Caddyfile`. Antes de borrar, exporta lo que quieras conservar (la aplicación exporta a Excel).

## Seguridad

- Cualquiera con la dirección ve la pantalla de login (hay bloqueo de un minuto tras 5 intentos fallidos). Usa contraseñas largas y no crees cuentas innecesarias.
- Sube solo datos ficticios o públicos.
- Cada análisis gasta saldo de la clave de Anthropic.
- Contraseña de `root` larga; el puerto 22 está abierto a internet.

## Qué no se ha probado

La guía se siguió paso a paso con Hetzner Cloud (Helsinki, CX23, Ubuntu 24.04): construcción con Docker, HTTPS con Caddy e inicio de sesión funcionaron. La IA real con documentos, la carga de datos de demostración y el rendimiento de los embeddings en 2 vCPU no se han verificado en el servidor.
