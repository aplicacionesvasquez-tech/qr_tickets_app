# Sistema simple de Tickets con QR (Flask)

## Requisitos
- Python 3.9+
- Instalar dependencias:
```
pip install -r requirements.txt
```

## Ejecutar
```
python app.py
```
Abre el navegador en: http://127.0.0.1:5000

## Uso
1. Crea tickets desde la página principal.
2. Haz clic en "Ver QR" para abrir/descargar la imagen del QR.
3. Puedes pegar el QR en una credencial o enviarlo al asistente.
4. En el acceso, abre `/scan` para usar la cámara del navegador (móvil/PC) y escanear. 
   - El sistema hará **check-in automático** si el ticket es válido.
5. Si un invitado abre el QR con su propio teléfono, la URL `/validar?code=...` también hará check-in y mostrará su estado.

## Notas
- Base de datos: `SQLite` (archivo `tickets.db` se crea automáticamente).
- Tipos soportados: `VIP` y `General`.
- Endpoints de ayuda:
  - `GET /api/tickets` → lista JSON de tickets.
  - `POST /api/checkin` (JSON: `{code: "...", mark: true}`) → valida y marca como usado.
