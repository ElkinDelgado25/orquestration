#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$DirectorioUsuario = [Environment]::GetFolderPath('UserProfile'),
    [switch]$Actualizar
)

$ErrorActionPreference = 'Stop'
$skills = @('orquestration', 'orquestar-agentes')
$usuario = [IO.Path]::GetFullPath($DirectorioUsuario)
$compartidas = Join-Path $usuario '.agents/skills'
$claude = Join-Path $usuario '.claude/skills'
$origen = Join-Path $PSScriptRoot 'skills'
$temporal = $null
$baseTemporal = (Resolve-Path -LiteralPath ([IO.Path]::GetTempPath())).Path.TrimEnd('\', '/')

try {
    if (-not (Test-Path -LiteralPath (Join-Path $origen 'orquestration/SKILL.md') -PathType Leaf)) {
        $temporal = Join-Path $baseTemporal ('orquestration-install-' + [guid]::NewGuid().ToString('N'))
        New-Item -Path $temporal -ItemType Directory | Out-Null
        $archivo = Join-Path $temporal 'orquestration.zip'
        $paquete = Join-Path $temporal 'paquete'
        $url = 'https://codeload.github.com/ElkinDelgado25/orquestration/zip/refs/tags/v1.0.1'
        Invoke-WebRequest -Uri $url -OutFile $archivo -UseBasicParsing
        Expand-Archive -LiteralPath $archivo -DestinationPath $paquete
        $origen = Join-Path $paquete 'orquestration-1.0.1/skills'
    }

    foreach ($skill in $skills) {
        $fuente = Join-Path $origen $skill
        $instalada = Join-Path $compartidas $skill
        $entradaClaude = Join-Path $claude $skill
        if (-not (Test-Path -LiteralPath (Join-Path $fuente 'SKILL.md') -PathType Leaf)) {
            throw "Falta la skill $skill en el paquete."
        }

        $actual = Get-Item -LiteralPath $instalada -Force -ErrorAction SilentlyContinue
        if ($null -ne $actual) {
            if (-not $actual.PSIsContainer -or $actual.LinkType) {
                throw "Ya existe una entrada en $instalada."
            }
            if ($Actualizar) {
                $cabecera = Join-Path $instalada 'SKILL.md'
                if (-not (Test-Path -LiteralPath $cabecera -PathType Leaf) -or
                    -not (Select-String -LiteralPath $cabecera -Pattern "^name:\s*$skill\s*$" -Quiet)) {
                    throw "La carpeta pertenece a otra instalacion: $instalada"
                }
            } else {
                foreach ($archivoOrigen in (Get-ChildItem -LiteralPath $fuente -File -Recurse)) {
                    $relativo = $archivoOrigen.FullName.Substring($fuente.Length + 1)
                    $archivoInstalado = Join-Path $instalada $relativo
                    if (-not (Test-Path -LiteralPath $archivoInstalado -PathType Leaf) -or
                        (Get-FileHash -LiteralPath $archivoOrigen.FullName).Hash -ne
                        (Get-FileHash -LiteralPath $archivoInstalado).Hash) {
                        throw "Ya existe una version diferente en $instalada. Usa -Actualizar."
                    }
                }
            }
        }

        $enlace = Get-Item -LiteralPath $entradaClaude -Force -ErrorAction SilentlyContinue
        if ($null -ne $enlace) {
            $destino = @($enlace.Target)[0]
            if (-not $enlace.LinkType -or -not $destino -or
                [IO.Path]::GetFullPath($destino) -ne $instalada) {
                throw "Claude ya usa esta ruta: $entradaClaude"
            }
        }
    }

    foreach ($base in @($compartidas, $claude)) {
        New-Item -Path $base -ItemType Directory -Force | Out-Null
    }
    foreach ($skill in $skills) {
        $instalada = Join-Path $compartidas $skill
        $entradaClaude = Join-Path $claude $skill
        if ($Actualizar -or -not (Test-Path -LiteralPath $instalada)) {
            Copy-Item -LiteralPath (Join-Path $origen $skill) -Destination $compartidas -Recurse -Force
        }
        if (-not (Test-Path -LiteralPath $entradaClaude)) {
            New-Item -Path $entradaClaude -ItemType Junction -Target $instalada | Out-Null
        }
    }
} finally {
    if ($temporal -and (Test-Path -LiteralPath $temporal -PathType Container)) {
        $resuelto = (Resolve-Path -LiteralPath $temporal).Path
        if ((Split-Path -Parent $resuelto) -eq $baseTemporal -and
            (Split-Path -Leaf $resuelto) -match '^orquestration-install-[a-f0-9]{32}$') {
            Remove-Item -LiteralPath $resuelto -Recurse -Force
        }
    }
}
Write-Output 'Orquestration instalado. En un chat nuevo usa /orquestration o $orquestration en Codex.'
