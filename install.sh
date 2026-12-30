#!/usr/bin/env bash
set -euo pipefail

usuario="$HOME"
actualizar=false

while (($#)); do
    case "$1" in
        --directorio)
            if (($# < 2)); then
                printf '%s\n' 'Falta la ruta después de --directorio.' >&2
                exit 2
            fi
            usuario="$2"
            shift 2
            ;;
        --actualizar)
            actualizar=true
            shift
            ;;
        *)
            printf 'Opción desconocida: %s\n' "$1" >&2
            exit 2
            ;;
    esac
done

mkdir -p -- "$usuario"
usuario="$(cd -- "$usuario" && pwd -P)"
compartidas="$usuario/.agents/skills"
claude="$usuario/.claude/skills"
origen="$(cd -- "$(dirname -- "$0")" && pwd -P)/skills"

if [[ ! -f "$origen/orquestration/SKILL.md" ]]; then
    temporal="$(mktemp -d)"
    trap 'rm -rf -- "$temporal"' EXIT
    url='https://codeload.github.com/ElkinDelgado25/orquestration/tar.gz/refs/tags/v1.0.0'
    curl --proto '=https' --fail --silent --show-error --location "$url" -o "$temporal/paquete.tar.gz"
    tar -xzf "$temporal/paquete.tar.gz" -C "$temporal"
    origen="$temporal/orquestration-1.0.0/skills"
fi

for skill in orquestration orquestar-agentes; do
    fuente="$origen/$skill"
    instalada="$compartidas/$skill"
    entrada_claude="$claude/$skill"
    if [[ ! -f "$fuente/SKILL.md" ]]; then
        printf 'Falta la skill %s en el paquete.\n' "$skill" >&2
        exit 1
    fi

    if [[ -e "$instalada" || -L "$instalada" ]]; then
        if [[ ! -d "$instalada" || -L "$instalada" ]]; then
            printf 'Ya existe una entrada en %s.\n' "$instalada" >&2
            exit 1
        fi
        if "$actualizar"; then
            if ! grep -q "^name:[[:space:]]*$skill[[:space:]]*$" "$instalada/SKILL.md"; then
                printf 'La carpeta pertenece a otra instalación: %s\n' "$instalada" >&2
                exit 1
            fi
        else
            while IFS= read -r -d '' archivo; do
                relativo="${archivo#"$fuente"/}"
                if ! cmp -s -- "$archivo" "$instalada/$relativo"; then
                    printf 'Ya existe una versión diferente en %s. Usa --actualizar.\n' "$instalada" >&2
                    exit 1
                fi
            done < <(find "$fuente" -type f -print0)
        fi
    fi

    if [[ -e "$entrada_claude" || -L "$entrada_claude" ]]; then
        if [[ ! -L "$entrada_claude" ]] ||
            [[ "$(cd -- "$entrada_claude" 2>/dev/null && pwd -P)" != "$(cd -- "$instalada" 2>/dev/null && pwd -P)" ]]; then
            printf 'Claude ya usa esta ruta: %s\n' "$entrada_claude" >&2
            exit 1
        fi
    fi
done

mkdir -p -- "$compartidas" "$claude"
for skill in orquestration orquestar-agentes; do
    instalada="$compartidas/$skill"
    if "$actualizar" || [[ ! -d "$instalada" ]]; then
        mkdir -p -- "$instalada"
        cp -R -- "$origen/$skill/." "$instalada/"
    fi
    if [[ ! -L "$claude/$skill" ]]; then
        ln -s -- "$instalada" "$claude/$skill"
    fi
done

printf '%s\n' 'Orquestration instalado. En un chat nuevo usa /orquestration o $orquestration en Codex.'
