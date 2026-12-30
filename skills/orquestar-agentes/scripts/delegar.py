"""Ejecuta encargos en las CLI locales y guarda sus resultados por ID."""

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid
from pathlib import Path

AGENTES = ("claude", "codex", "agy", "copilot")
WINDOWS = os.name == "nt"
LOCAL = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state")
TAREAS = LOCAL / "orquestar-agentes" / "tareas"
ACTIVAS = {"en_cola", "en_curso"}


def buscar_cli(agente: str) -> str:
    if WINDOWS:
        instaladas = {
            "claude": Path.home() / ".local" / "bin" / "claude.exe",
            "agy": LOCAL / "agy" / "bin" / "agy.exe",
            "copilot": LOCAL / "GitHubCopilotCLI" / "copilot.exe",
        }
        ruta = instaladas.get(agente)
        if ruta is not None and ruta.is_file():
            return str(ruta)

    ruta_en_path = shutil.which(agente)
    if ruta_en_path and "copilot-shim" not in Path(ruta_en_path).parts:
        return ruta_en_path
    raise ValueError(f"No se encontró la CLI de {agente}.")


def preparar_llamada(tarea: dict, encargo: str) -> tuple[list[str], bytes | None]:
    agente = tarea["agente"]
    editar = tarea["modo"] == "edicion"
    pruebas = tarea["modo"] == "pruebas"
    alcance = {
        "lectura": "Trabaja en modo de lectura con los archivos y datos del encargo.",
        "edicion": "Edita solamente los archivos autorizados en el encargo.",
        "pruebas": "Ejecuta las pruebas del encargo en su entorno autorizado y conserva los archivos fuente.",
    }[tarea["modo"]]
    prompt = (
        f"Eres el agente delegado. Trabaja en el directorio actual. {alcance} "
        "Devuelve el resultado en el formato solicitado. Si falta acceso o permiso, "
        f"indícalo. El coordinador gestiona las demás delegaciones.\n\n{encargo}"
    )
    ejecutable = tarea["ejecutable"]
    if agente == "codex":
        sandbox = "workspace-write" if editar or pruebas else "read-only"
        argumentos = [
            "--ask-for-approval", "never", "exec", "--sandbox", sandbox,
            "--ephemeral", "--color", "never", "--skip-git-repo-check",
        ]
        if pruebas:
            argumentos.extend(["-c", "sandbox_workspace_write.network_access=true"])
        instalacion_wsl = tarea.get("codex_wsl")
        if instalacion_wsl:
            argumentos.extend(["--ignore-user-config", "-"])
            return [
                ejecutable, "--distribution", instalacion_wsl["distribucion"],
                "--cd", tarea["directorio"], "--exec", "env",
                f"CODEX_HOME={instalacion_wsl['home']}", "timeout", "--kill-after=5s",
                f"{tarea['limite_segundos']}s", instalacion_wsl["binario"], *argumentos,
            ], prompt.encode("utf-8")
        return [ejecutable, *argumentos, "-"], prompt.encode("utf-8")
    if agente == "claude":
        modo, herramientas = {
            "lectura": ("plan", "Read,Grep,Glob"),
            "edicion": ("acceptEdits", "Read,Grep,Glob,Edit,Write"),
            "pruebas": ("dontAsk", "Read,Grep,Glob,Bash,PowerShell"),
        }[tarea["modo"]]
        argumentos = [
            "--print", "--output-format", "text", "--no-session-persistence",
            "--permission-mode", modo, "--permission-prompts", "none",
            "--strict-mcp-config", "--tools", herramientas,
        ]
        return [ejecutable, *argumentos], prompt.encode("utf-8")
    if agente == "agy":
        modo = {"lectura": "plan", "edicion": "accept-edits", "pruebas": "auto"}[tarea["modo"]]
        argumentos = [
            "--mode", modo, "--no-server", "--sandbox",
            "--disable-slash-commands", "--output-format", "text",
            "--print-timeout", f"{tarea['limite_segundos']}s",
        ]
        if tarea.get("comandos_agy"):
            patrones = [re.escape(comando).replace(r"\ ", " ") for comando in tarea["comandos_agy"]]
            permisos = {"permissions": {"allow": [f"command(regex:^{patron}$)" for patron in patrones]}}
            argumentos.extend(["--settings", json.dumps(permisos)])
        return [ejecutable, *argumentos, "--print", prompt], None

    herramientas = ["view", "glob", "grep"]
    permisos = "--allow-tool=write" if editar else "--deny-tool=write"
    if editar:
        herramientas.extend(["edit", "create", "apply_patch"])
    if pruebas:
        herramientas.extend(["bash", "powershell"])
    argumentos = [
        "--silent", "--stream", "off", "--no-ask-user", "--trust-folder",
        "--disable-builtin-mcps", permisos, "--available-tools", *herramientas,
        "--prompt", prompt,
    ]
    return [ejecutable, *argumentos], None


def escribir_estado(carpeta: Path, tarea: dict) -> None:
    temporal = carpeta / "estado.tmp"
    temporal.write_text(json.dumps(tarea), encoding="utf-8")
    for intento in range(5):
        try:
            temporal.replace(carpeta / "estado.json")
            return
        except PermissionError:
            if intento == 4:
                raise
            time.sleep(0.05)


def leer_estado(carpeta: Path) -> dict:
    tarea = json.loads((carpeta / "estado.json").read_text(encoding="utf-8"))
    if tarea["estado"] in ACTIVAS and time.time() > tarea["vence"] + 20:
        tarea["estado"] = "sin_confirmar"
    return tarea


def iniciar(args: argparse.Namespace) -> dict:
    if os.environ.get("ORQUESTAR_AGENTE_DELEGADO"):
        raise ValueError("El coordinador debe iniciar las delegaciones.")
    directorio = Path(args.directorio).resolve(strict=True)
    if not directorio.is_dir():
        raise ValueError(f"El directorio de trabajo no existe: {directorio}")
    instalacion_wsl = None
    ajustes_wsl = TAREAS.parent / "codex-wsl.json"
    if WINDOWS and args.agente == "codex" and ajustes_wsl.is_file():
        instalacion_wsl = json.loads(ajustes_wsl.read_text(encoding="utf-8"))
        ejecutable = shutil.which("wsl.exe")
        if ejecutable is None:
            raise ValueError("No se encontró WSL para ejecutar Codex.")
    else:
        ejecutable = buscar_cli(args.agente)
    encargo = Path(args.encargo).read_text(encoding="utf-8-sig").strip()
    if not encargo:
        raise ValueError("El archivo del encargo está vacío.")
    if WINDOWS and args.agente in {"agy", "copilot"} and len(encargo.encode("utf-16-le")) > 24_000:
        raise ValueError("Resume el encargo y referencia los archivos largos por ruta.")
    if not 1 <= args.limite <= 3600:
        raise ValueError("El límite debe estar entre 1 y 3600 segundos.")
    if args.permitir_comando and (args.agente != "agy" or not args.pruebas):
        raise ValueError("--permitir-comando se usa con --agente agy --pruebas.")

    identificador = uuid.uuid4().hex
    carpeta = TAREAS / identificador
    carpeta.mkdir(parents=True)
    (carpeta / "encargo.txt").write_text(encargo, encoding="utf-8")
    ahora = time.time()
    tarea = {
        "id": identificador,
        "agente": args.agente,
        "ejecutable": ejecutable,
        "directorio": str(directorio),
        "modo": "pruebas" if args.pruebas else ("edicion" if args.editar else "lectura"),
        "estado": "en_cola",
        "creada": ahora,
        "vence": ahora + args.limite,
        "limite_segundos": args.limite,
        "salida": str(carpeta / "salida.txt"),
        "errores": str(carpeta / "errores.txt"),
    }
    if instalacion_wsl:
        tarea["codex_wsl"] = instalacion_wsl
    if args.permitir_comando:
        tarea["comandos_agy"] = args.permitir_comando
    escribir_estado(carpeta, tarea)
    try:
        with (carpeta / "lanzador.txt").open("ab") as registro:
            subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "_ejecutar", identificador],
                stdin=subprocess.DEVNULL,
                stdout=registro,
                stderr=registro,
                creationflags=subprocess.DETACHED_PROCESS if WINDOWS else 0,
                start_new_session=not WINDOWS,
            )
    except OSError as error:
        tarea.update(estado="fallida", detalle=str(error))
        escribir_estado(carpeta, tarea)
    return tarea


def terminar_proceso(proceso: subprocess.Popen) -> None:
    if WINDOWS and proceso.poll() is None:
        try:
            subprocess.run(
                ["taskkill.exe", "/PID", str(proceso.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
    if not WINDOWS:
        try:
            os.killpg(proceso.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    if proceso.poll() is None:
        proceso.kill()
    proceso.wait(timeout=5)


def ejecutar(carpeta: Path) -> None:
    tarea = leer_estado(carpeta)
    tarea.update(estado="en_curso", vence=time.time() + tarea["limite_segundos"])
    escribir_estado(carpeta, tarea)
    entorno = dict(os.environ, ORQUESTAR_AGENTE_DELEGADO="1")
    encargo = (carpeta / "encargo.txt").read_text(encoding="utf-8")
    argumentos, entrada = preparar_llamada(tarea, encargo)
    try:
        with Path(tarea["salida"]).open("wb") as salida, Path(tarea["errores"]).open("wb") as errores:
            with subprocess.Popen(
                argumentos,
                cwd=tarea["directorio"],
                env=entorno,
                stdin=subprocess.PIPE if entrada is not None else subprocess.DEVNULL,
                stdout=salida,
                stderr=errores,
                creationflags=subprocess.CREATE_NO_WINDOW if WINDOWS else 0,
                start_new_session=not WINDOWS,
            ) as proceso:
                try:
                    proceso.communicate(input=entrada, timeout=tarea["limite_segundos"])
                    estado = "terminada" if proceso.returncode == 0 else "fallida"
                    tarea.update(estado=estado, codigo=proceso.returncode)
                except subprocess.TimeoutExpired:
                    terminar_proceso(proceso)
                    tarea["estado"] = "tiempo_agotado"
    except (OSError, subprocess.TimeoutExpired) as error:
        tarea.update(estado="fallida", detalle=str(error))
    tarea["finalizada"] = time.time()
    escribir_estado(carpeta, tarea)


def identificar(texto: str) -> str:
    if re.fullmatch("[a-f0-9]{32}", texto) is None:
        raise argparse.ArgumentTypeError("Usa el ID que devolvió iniciar.")
    return texto


def esperar(carpeta: Path, segundos: int) -> dict:
    fin = time.monotonic() + segundos
    tarea = leer_estado(carpeta)
    while tarea["estado"] in ACTIVAS and time.monotonic() < fin:
        time.sleep(0.5)
        tarea = leer_estado(carpeta)
    return tarea


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    comandos = parser.add_subparsers(dest="comando", required=True)
    inicio = comandos.add_parser("iniciar", help="Inicia una delegación y devuelve su ID.")
    inicio.add_argument("--agente", choices=AGENTES, required=True)
    inicio.add_argument("--directorio", default=".")
    inicio.add_argument("--encargo", required=True, help="Archivo de texto UTF-8.")
    modos = inicio.add_mutually_exclusive_group()
    modos.add_argument("--editar", action="store_true", help="Permite los cambios indicados en el encargo.")
    modos.add_argument("--pruebas", action="store_true", help="Ejecuta las verificaciones del encargo.")
    inicio.add_argument("--limite", type=int, default=300, help="Límite en segundos.")
    inicio.add_argument(
        "--permitir-comando", action="append", help="Comando exacto autorizado para una prueba de AGY."
    )
    comandos.add_parser("listar").add_argument("--directorio")
    for comando in ("estado", "esperar", "salida", "_ejecutar"):
        subparser = comandos.add_parser(comando)
        subparser.add_argument("id", type=identificar)
        if comando == "esperar":
            subparser.add_argument("--segundos", type=int, default=40)
        if comando == "salida":
            subparser.add_argument("--errores", action="store_true")
    args = parser.parse_args()
    try:
        if args.comando == "iniciar":
            resultado = iniciar(args)
        elif args.comando == "listar":
            ruta = Path(args.directorio).resolve() if args.directorio else None
            tareas = [leer_estado(estado.parent) for estado in TAREAS.glob("*/estado.json")]
            resultado = sorted(
                (tarea for tarea in tareas if ruta is None or Path(tarea["directorio"]) == ruta),
                key=lambda tarea: tarea["creada"],
                reverse=True,
            )[:30]
        else:
            carpeta = TAREAS / args.id
            if args.comando == "_ejecutar":
                ejecutar(carpeta)
                return 0
            if args.comando == "salida":
                tarea = leer_estado(carpeta)
                ruta = Path(tarea["errores" if args.errores else "salida"])
                if ruta.is_file():
                    print(ruta.read_text(encoding="utf-8", errors="replace")[-16_000:], end="")
                return 0
            if args.comando == "esperar" and not 1 <= args.segundos <= 55:
                raise ValueError("Usa entre 1 y 55 segundos por consulta.")
            resultado = esperar(carpeta, args.segundos) if args.comando == "esperar" else leer_estado(carpeta)
        print(json.dumps(resultado, indent=2))
        return int(args.comando == "iniciar" and resultado["estado"] == "fallida")
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
