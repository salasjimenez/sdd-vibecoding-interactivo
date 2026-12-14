#!/usr/bin/env bash
# SAMURAI - comandos unificados para Windows Git Bash / Linux / macOS.
# Uso: bash tools/dev.sh up|down|logs|status|diagnose|check|test|scan|smoke|local|doctor
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

ACTION="${1:-up}"

fail() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

need() {
    command -v "$1" >/dev/null 2>&1 || fail "No se encontro '$1' en PATH."
}

require_docker() {
    need docker
    docker info >/dev/null 2>&1 || fail "Docker Desktop/Engine no esta iniciado."
    docker compose version >/dev/null 2>&1 || fail "Instala Docker Compose v2."
    docker compose -f compose.dev.yaml -p samurai config --quiet
}

compose() {
    docker compose -f compose.dev.yaml -p samurai "$@"
}

http_ok() {
    # No usar proxies del sistema para las solicitudes a localhost.
    curl --noproxy '*' --fail --silent --show-error --max-time 10 \
        --output /dev/null "http://127.0.0.1:5127${1}"
}

show_diagnostics() {
    printf '\n=== ESTADO DEL CONTENEDOR ===\n'
    compose ps -a || true
    printf '\n=== ULTIMOS LOGS DEL SERVIDOR ===\n'
    compose logs --no-color --tail=120 samurai-dev || true
    printf '\n=== PRUEBA HTTP DESDE EL CONTENEDOR ===\n'
    compose exec -T samurai-dev sh -c \
        'curl --noproxy "*" -sS -v --max-time 8 -o /dev/null http://127.0.0.1:5127/' || true
    printf '\n=== PRUEBA HTTP DESDE WINDOWS/HOST ===\n'
    curl --noproxy '*' --silent --show-error --verbose --max-time 8 \
        --output /dev/null http://127.0.0.1:5127/ || true
}

case "$ACTION" in
    up)
        require_docker
        need curl
        printf 'SAMURAI: construyendo e iniciando contenedor de desarrollo...\n'
        if ! compose up -d --build --wait --wait-timeout 300; then
            printf 'ERROR: el contenedor no alcanzo el estado saludable.\n' >&2
            show_diagnostics
            exit 1
        fi
        if ! http_ok / || ! http_ok /estado; then
            printf 'ERROR: Docker arranco, pero SAMURAI no responde por HTTP en localhost:5127.\n' >&2
            show_diagnostics
            exit 1
        fi
        printf '\nPASS: SAMURAI responde en http://localhost:5127/ y /estado\n'
        printf 'Comandos: bash tools/dev.sh logs | diagnose | check | down\n'
        ;;
    down)
        require_docker
        compose down --remove-orphans
        printf 'SAMURAI detenido. La cache NuGet se conserva.\n'
        ;;
    logs)
        require_docker
        compose logs -f --tail=100 samurai-dev
        ;;
    status)
        require_docker
        compose ps -a
        ;;
    diagnose)
        require_docker
        need curl
        show_diagnostics
        ;;
    smoke)
        need curl
        http_ok /
        http_ok /estado
        printf 'PASS: rutas / y /estado responden correctamente.\n'
        ;;
    local)
        need dotnet
        printf 'SAMURAI: dotnet watch con SDK local en http://localhost:5127/\n'
        exec dotnet watch --project Samurai.Web/Samurai.Web.csproj run --launch-profile http
        ;;
    test)
        require_docker
        compose build samurai-dev
        compose run --rm --no-deps -T samurai-dev dotnet test Samurai.sln -c Debug
        ;;
    check)
        require_docker
        compose build samurai-dev
        compose run --rm --no-deps -T samurai-dev bash -ceu '
            python3 tools/verify_stage1.py
            python3 tools/verify_stage2.py
            python3 tools/verify_stage2_polish.py
            python3 tools/verify_stage3.py
            python3 tools/verify_stage4.py
            dotnet restore Samurai.sln
            dotnet build Samurai.sln -c Debug --no-restore
            dotnet test Samurai.sln -c Debug --no-restore
            dotnet package list Samurai.sln --vulnerable --include-transitive
            echo "PASS: validadores, compilacion, pruebas y consulta de auditoria."
        '
        ;;
    scan)
        require_docker
        need trivy
        compose build samurai-dev
        trivy image --scanners vuln --severity HIGH,CRITICAL --exit-code 1 samurai-dev:etapa4
        printf 'PASS: imagen Docker sin hallazgos HIGH/CRITICAL en la base actual de Trivy.\n'
        ;;
    doctor)
        require_docker
        printf '=== Docker ===\n'
        docker --version
        docker compose version
        printf '=== SDK declarado ===\n'
        python3 -c 'import json; print(json.load(open("global.json", encoding="utf-8"))["sdk"])' 2>/dev/null || cat global.json
        printf '=== Configuracion Compose ===\n'
        compose config --quiet
        printf 'PASS: herramientas y sintaxis Compose disponibles.\n'
        ;;
    *)
        cat <<'HELP'
Uso: bash tools/dev.sh COMANDO
  up      Inicia Docker y exige HTTP correcto antes de reportar PASS.
  down    Detiene el entorno; no elimina el volumen NuGet.
  logs    Sigue los logs del servidor y de dotnet watch.
  status  Muestra el estado del contenedor.
  diagnose Muestra estado, logs y pruebas HTTP interna/externa.
  smoke   Comprueba / y /estado por HTTP.
  local   Ejecuta dotnet watch con el SDK instalado en Windows.
  test    Ejecuta los tests xUnit dentro de Docker.
  check   Ejecuta validadores Python, restore, build, tests y auditoria NuGet.
  scan    Audita vulnerabilidades HIGH/CRITICAL con Trivy (opcional, gratuito).
  doctor  Revisa Docker, Compose y la configuracion.
HELP
        exit 2
        ;;
esac
