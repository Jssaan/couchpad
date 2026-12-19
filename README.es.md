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

## Requisitos

- Windows 10 u 11
- Python 3.10 o más nuevo (hay un instalador planeado, ver "Próximos pasos")
- Celular y PC en la misma red

## Instalar (desde el código)

```powershell
git clone https://github.com/Jssaan/couchpad.git
cd couchpad
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m couchpad
```

La primera vez pide una contraseña (mínimo 8 caracteres) y muestra la
dirección para abrir en el celular, por ejemplo `http://192.168.0.15:8765`.
Aparece un ícono en la bandeja, al lado del reloj.

### Firewall de Windows

Si el celular no conecta, permití el puerto una vez (como administrador) y
fijate que tu red WiFi esté como **Privada**:

```powershell
netsh advfirewall firewall add rule name="Couchpad" dir=in action=allow protocol=TCP localport=8765 profile=private
```

### Iniciar con Windows (a pedido)

`launcher.py` es un "portero" mínimo (~15 MB de RAM, 0 % de CPU, solo
librería estándar) que espera al celular. Cuando abrís la página arranca
Couchpad, que se apaga solo tras unos minutos sin uso. Creá un acceso directo
en `shell:startup` que ejecute:

```
<repo>\.venv\Scripts\pythonw.exe "<repo>\launcher.py"
```

## Seguridad

- Solo red local: se rechazan conexiones desde IPs públicas. **No** abras el
  puerto en el router.
- Contraseña guardada como hash; 5 intentos fallidos bloquean el ingreso 5 minutos.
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

La estructura del código está explicada en el [README en inglés](README.md#project-layout).

## Próximos pasos

1. ~~Ordenar el proyecto~~
2. **Primer uso fácil:** ventana de bienvenida con QR, vinculación del
   celular aprobada en la PC, lista de celulares vinculados, "Mostrar QR" en
   la bandeja.
3. **Instalador:** un `.exe` que configura el firewall y el arranque con
   Windows, publicado automáticamente en GitHub Releases.
4. HTTPS, interfaz en inglés, macOS.

## Licencia

[MIT](LICENSE)
