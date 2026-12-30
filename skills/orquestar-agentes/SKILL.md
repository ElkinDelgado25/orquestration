---
name: orquestar-agentes
description: Delega y supervisa tareas locales entre Claude Code, Codex, GitHub Copilot CLI y Antigravity (agy). Usa esta skill cuando el usuario nombre otro agente para una tarea, pida repartir trabajo entre aplicaciones o quiera consultar el avance y los resultados de agentes delegados.
---

# Orquestar agentes

La aplicación que recibe la petición coordina. El lanzador de esta skill ejecuta
a los agentes locales con sus propias cuentas y conserva el estado y la salida.

## Activar el modo

En Claude, Copilot y Antigravity, escribe `/orquestration`. En el modo Codex de
ChatGPT, usa `$orquestration`. Un comando solo activa el modo en ese chat y
espera la tarea. Si la tarea viene en el mismo mensaje, empieza de inmediato.
Mantén este flujo para las siguientes peticiones del chat hasta que el usuario
pida salir del modo.

> /orquestration Revisa el código y pruébalo. Manda a AGY a probar la API REST y a ChatGPT a probar la web.

Para este reparto, revisa el código desde la app coordinadora. Arranca los
servicios del proyecto si la prueba los necesita y comparte el entorno de
pruebas con los agentes. AGY ejecuta los métodos y rutas de la API que
correspondan al flujo y reporta respuestas, errores y evidencia. Para
ChatGPT, usa el navegador de pruebas del propio entorno si coordina ChatGPT.
Si coordina otra aplicación, delega a Codex de ChatGPT con las pruebas de
navegador del proyecto, como Playwright. Recoge los pasos verificados y
señala los que quedaron bloqueados. Usa `--pruebas` en los encargos que
requieren ejecutar tests. Para AGY, añade `--permitir-comando` con el comando
exacto incluido en el encargo cuando la prueba necesite una autorización
local, por ejemplo para una solicitud a la API de prueba. Si algún servicio se
inició solo para las pruebas, ciérralo al terminar.

## Repartir el trabajo

1. Usa el agente y el alcance que pidió el usuario. Si deja el reparto abierto,
   elige Copilot para cambios acotados, documentación o tests, AGY para revisar
   salidas de builds, interfaz o incidencias, y Claude o Codex para implementación,
   análisis y segunda revisión. El coordinador verifica el resultado.
2. Prepara un encargo UTF-8 por tarea. Especifica objetivo, directorio, archivos
   permitidos, pasos de verificación y entregable. Comparte solo el contexto
   necesario. Una revisión de un build en curso debe partir del log o del estado
   registrado por la herramienta que lo inició.
3. Inicia cada tarea y guarda su ID. Delega pasos independientes en paralelo.
   Si varios agentes van a escribir, usa rutas disjuntas o worktrees separados.
   Pasa al siguiente paso cuando el resultado que necesita esté disponible.
4. Consulta el estado y recoge la salida. Revisa el diff y ejecuta las
   verificaciones que correspondan antes de dar por terminado el trabajo.

## Lanzar desde una aplicación local

Usa el shell en el equipo que tiene instaladas las CLI y resuelve
`scripts/delegar.py` desde esta skill. Este es el flujo en Windows PowerShell.

```powershell
$lanzador = Join-Path $env:USERPROFILE '.agents/skills/orquestar-agentes/scripts/delegar.py'
python $lanzador iniciar --agente codex --directorio . --encargo 'C:/ruta/revision.txt'
python $lanzador listar --directorio .
python $lanzador estado <id>
python $lanzador esperar <id> --segundos 40
python $lanzador salida <id>
python $lanzador salida <id> --errores
```

En Git Bash, llama al mismo archivo con
`python "$HOME/.agents/skills/orquestar-agentes/scripts/delegar.py"`.
Los identificadores de proveedor son `claude`, `codex`, `agy` y `copilot`.
El modo inicial es lectura. Añade `--editar` para un cambio de archivos que
el usuario haya autorizado y delimita esos archivos en el encargo.
El límite inicial por tarea es de 300 segundos y se ajusta con `--limite`.

`esperar` hace una consulta acotada. Si una tarea sigue activa, vuelve a esperar
cuando necesites su resultado. `terminada` indica que la CLI salió con código
cero. Verifica el entregable. Si falla, revisa `salida <id> --errores` y muestra el
bloqueo, en especial si la herramienta requiere que el usuario inicie sesión.
En `sin_confirmar`, conserva el ID y comprueba el estado antes de reintentar.

## Sesiones y acceso desde ChatGPT

Para agentes que ya corren en Orca o Herdr, usa los comandos de seguimiento
de esa aplicación con el identificador de su sesión. Consulta
[acceso y seguimiento](references/acceso.md) para esas sesiones y para abrir
el proyecto del PC desde ChatGPT.
