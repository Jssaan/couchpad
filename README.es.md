# Couchpad

**Controlá tu PC con Windows desde el celular, por el WiFi de tu casa.**
Pantalla en vivo donde tocás y hace clic, touchpad y teclado, energía con
tiempo para cancelar, multimedia, apps, procesos y recursos: todo desde el
navegador del celular, sin instalar ninguna app.

[Read in English](README.md)

## Qué hace

- **Control remoto:** la pantalla de la PC en vivo, a todo el ancho del
  celular. Tocás la imagen y hace clic ahí mismo; mantener = clic derecho;
  dos dedos = zoom (la vista sigue al puntero). Touchpad con franja de
  scroll, teclas especiales y escritura en vivo.
- **Energía:** apagar, reiniciar, suspender, bloquear, o programarlo. Todo
  espera 15 s y muestra un aviso en la PC con botón **Cancelar**.
- **Multimedia:** qué está sonando (Spotify, YouTube, VLC…), play/pausa,
  siguiente y volumen.
- **Apps abiertas:** ventanas agrupadas por app, con CPU/RAM y botón para cerrar.
- **Recursos:** CPU, RAM, disco, batería, red.
- **Procesos:** lista ordenable; los del sistema están protegidos.
- **Pantalla:** captura de cualquier monitor cuando la pedís.
- **Actividad:** registro opcional de apps abiertas/cerradas (solo nombres
  de procesos, nunca teclas).

## Instalar

1. Bajá **`Couchpad-Setup-x.y.z.exe`** desde
   [Releases](https://github.com/Jssaan/couchpad/releases) y ejecutalo.
   Windows 10 u 11 de 64 bits. No hace falta Python.
2. Al terminar se abre una ventana con un **código QR**: escanealo con la
   cámara del celular (en la misma WiFi que la PC). Listo.

El instalador habilita Couchpad en el firewall de Windows (solo redes
privadas) y, si dejás tildada la casilla, lo inicia con Windows: espera al
celular casi sin consumir nada y abre el panel completo solo cuando entrás.
Para ver el QR de nuevo, abrí **Couchpad** desde el menú Inicio.

> Windows puede mostrar "Windows protegió su PC" porque el instalador
> todavía no está firmado: tocá **Más información → Ejecutar de todas formas**.

Al desinstalar se quitan la regla del firewall y el inicio automático. Tus
datos quedan en `%APPDATA%\Couchpad` (borrá esa carpeta si querés sacarlos).

## Usar desde el código

Con Python 3.10 o más nuevo:

```powershell
git clone https://github.com/Jssaan/couchpad.git
cd couchpad
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m couchpad
```

Se abre la misma ventana con el QR: lo escaneás con la cámara
del celular y listo, sin contraseña. Aparece un ícono en la bandeja, al lado
del reloj; su opción **"Vincular un celular…"** vuelve a mostrar el QR y la
lista de celulares vinculados.

También podés escribir en el navegador del celular la dirección que muestra
la ventana (por ejemplo `192.168.0.15:8765`) y tocar **"Vincular este
celular"**: en la PC aparece un aviso con un código de 4 números para
permitir o rechazar.

¿Preferís contraseña? `python -m couchpad --set-password` (opcional).

### Firewall de Windows

El instalador lo hace solo. Desde el código, si el celular no conecta,
permití el puerto una vez (como administrador) y fijate que tu red WiFi esté
como **Privada**:

```powershell
netsh advfirewall firewall add rule name="Couchpad" dir=in action=allow protocol=TCP localport=8765 profile=private
```

### Iniciar con Windows (a pedido)

`couchpad --background` es un "portero" mínimo (0 % de CPU; ~15 MB de RAM
desde el código, ~40 MB como .exe) que espera al celular. Cuando abrís la
página arranca el panel completo, que se apaga solo tras unos minutos sin
uso. El instalador lo configura; desde el código, creá un acceso directo en
`shell:startup` que ejecute (con la carpeta del repo en "Iniciar en"):

```
<repo>\.venv\Scripts\pythonw.exe -m couchpad --background
```

## Seguridad

- Solo red local: se rechazan conexiones desde IPs públicas. **No** abras el
  puerto en el router.
- Los celulares se vinculan desde la PC (QR o aviso para aceptar). Cada uno
  guarda un token aleatorio en una cookie; acá solo queda su hash SHA-256, y
  quitar un celular de la lista le corta el acceso en el momento.
- Contraseña opcional guardada como hash; 5 intentos fallidos la bloquean 5 minutos.
- Cookie de sesión HttpOnly/SameSite, token CSRF en todas las acciones y una
  política de seguridad (CSP) que solo permite los scripts propios.
- El tráfico va sin cifrar dentro de tu red: usalo en redes de confianza.
- Mientras Couchpad está encendido, su ícono siempre se ve en la PC.

Tus datos (configuración, registro de actividad) viven en
`%APPDATA%\Couchpad`, nunca dentro del repositorio.

## Liviano

En reposo usa ~0 % de CPU. Cada pantalla consulta solo mientras está abierta
y visible en el celular. Corre con prioridad baja y en modo eficiencia de
Windows 11, así nunca le saca rendimiento a un juego.

## Desarrollo

```powershell
.venv\Scripts\pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m pyflakes couchpad tests
```

La estructura del código y cómo publicar una versión están en el
[README en inglés](README.md#project-layout).

## Próximos pasos

1. ~~Ordenar el proyecto~~
2. ~~Primer uso fácil: vincular con QR, aceptar en la PC, lista de celulares~~
3. ~~Instalador con firewall e inicio con Windows, armado por GitHub Actions~~
4. HTTPS, interfaz en inglés, macOS.

## Licencia

[MIT](LICENSE)
