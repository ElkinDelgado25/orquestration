# Acceso y seguimiento

## ChatGPT

En la app de escritorio, abre el proyecto local en Codex y pide
`$orquestar-agentes`. La skill vive en `~/.agents/skills` y las cuatro CLI
corren en el PC que contiene el proyecto.

Para vincular el iPhone, en ChatGPT de escritorio abre **Settings >
Connections > Control this Mac or PC** y selecciona **Set up** o **Add**.
Luego abre **Codex** o **Remote** en ChatGPT del iPhone, selecciona el PC y
abre el proyecto. Usa la misma cuenta y workspace en ambos dispositivos.
Mantén la app de escritorio abierta y el PC despierto y conectado.

El chat web independiente puede usar una app MCP privada compatible con
su plan y permisos de workspace. Para un servidor alojado en el PC,
OpenAI documenta Secure MCP Tunnel. Esa conexión requiere configurar
una app y un servidor MCP autorizados.

- [Conexiones remotas de ChatGPT](https://learn.chatgpt.com/docs/remote-connections)
- [Ubicaciones de las skills en Codex](https://learn.chatgpt.com/docs/build-skills)
- [Conectar servidores MCP personalizados a ChatGPT](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt)

## Sesiones que ya están en Orca o Herdr

Si el usuario eligió Orca para ejecutar o supervisar el trabajo, carga
`orca skills get orchestration` y sigue la guía de esa versión.
Los identificadores que Orca admite para los cuatro agentes son
`claude`, `codex`, `copilot` y `antigravity`. Consulta las tareas con
`orca orchestration task-list --environment local --run <run-id>` y el
resultado de una asignación con
`orca orchestration worker-read --dispatch <dispatch-id>`.
Atiende las notificaciones de Orca para el seguimiento activo.

Si el usuario eligió una sesión existente de Herdr, carga `herdr --skill`.
Consulta `herdr --session <sesion> agent list` y
`herdr --session <sesion> agent wait <id> --until done --until blocked --timeout 30000`.
Usa el estado y la salida del agente correspondiente en el informe.

- [Agentes admitidos en Orca](https://orca.dev/docs/agents/supported)
- [Agentes en Herdr](https://herdr.dev/tui/docs/agents/)
