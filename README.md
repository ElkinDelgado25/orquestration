# Orquestration

Activa un modo de trabajo en tu chat y delega revisiones, cambios acotados y pruebas entre **Claude Code**, **Codex de ChatGPT**, **GitHub Copilot CLI** y **Antigravity**.

[![Instalar en Windows](https://img.shields.io/badge/Windows-Descargar%20PowerShell-1766d2?style=for-the-badge)](https://github.com/ElkinDelgado25/orquestration/releases/latest/download/install.ps1)
[![Instalar en macOS o Linux](https://img.shields.io/badge/macOS%20%2F%20Linux-Descargar%20Bash-236c50?style=for-the-badge)](https://github.com/ElkinDelgado25/orquestration/releases/latest/download/install.sh)

## Instalar

Descarga el instalador de tu sistema, abre una terminal en esa carpeta y ejecútalo.

**Windows**

```powershell
Unblock-File -LiteralPath .\install.ps1
.\install.ps1
```

**macOS y Linux**

```bash
bash ./install.sh
```

Necesitas **Python 3.10 o posterior** y las CLI de los agentes que quieras usar. Inicia sesión en cada herramienta con tu cuenta. El instalador registra la skill para tu usuario en `~/.agents/skills` y la enlaza a Claude Code en `~/.claude/skills`. Para actualizar una instalación existente, ejecuta `.\install.ps1 -Actualizar` o `bash ./install.sh --actualizar`.

## Usar el modo

En Claude Code, Copilot CLI o Antigravity escribe `/orquestration`. En Codex usa `$orquestration`. Puedes activar el modo primero y dar la orden después o escribir todo en el mismo mensaje.

> Revisa el código y pruébalo. Manda a AGY a probar la API REST y a ChatGPT a probar la web.

El chat que recibe la orden coordina el trabajo. AGY ejecuta las comprobaciones de API del proyecto. Para probar la web, ChatGPT usa su navegador cuando está disponible y Codex puede ejecutar las pruebas de navegador del proyecto al recibir un encargo desde otra app. Cada delegación tiene un ID para consultar su avance, salida y errores.

Desde ChatGPT en el iPhone, abre **Codex** o **Remote**, selecciona el PC conectado y entra al proyecto local. [Conexiones remotas de ChatGPT](https://learn.chatgpt.com/docs/remote-connections)

[Ver la skill y sus comandos](skills/orquestar-agentes/SKILL.md) · [Acceso y seguimiento](skills/orquestar-agentes/references/acceso.md)
