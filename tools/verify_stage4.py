#!/usr/bin/env python3
"""Valida archivos de infraestructura de la Etapa 4 sin paquetes externos.

No reemplaza docker compose config, build, tests reales o escaneo de la imagen.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    ".gitignore",
    ".dockerignore",
    "Dockerfile.dev",
    "compose.dev.yaml",
    ".devcontainer/devcontainer.json",
    "tools/dev.sh",
    "global.json",
    "Samurai.Web/Samurai.Web.csproj",
    "Samurai.Web/Properties/launchSettings.json",
)


def main() -> int:
    errors: list[str] = []
    for name in FILES:
        if not (ROOT / name).is_file():
            errors.append(f"Falta: {name}")
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    dockerfile = (ROOT / "Dockerfile.dev").read_text(encoding="utf-8")
    compose = (ROOT / "compose.dev.yaml").read_text(encoding="utf-8")
    script = (ROOT / "tools/dev.sh").read_text(encoding="utf-8")
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    dockerignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    dc = json.loads((ROOT / ".devcontainer/devcontainer.json").read_text(encoding="utf-8"))
    sdk = json.loads((ROOT / "global.json").read_text(encoding="utf-8"))["sdk"]

    def check(ok: bool, detail: str) -> None:
        if not ok:
            errors.append(detail)

    check(sdk["version"].startswith("10.0.4") and sdk["rollForward"] == "latestPatch",
          "global.json debe permanecer en SDK 10.0.4xx con latestPatch")
    check("FROM mcr.microsoft.com/dotnet/sdk:10.0.405-noble" in dockerfile,
          "Dockerfile.dev no usa el SDK 10.0.405-noble validado")
    check("USER app" in dockerfile, "Dockerfile.dev debe usar usuario no-root")
    check("python3" in dockerfile and "curl" in dockerfile,
          "Faltan python3 y curl para validadores y healthcheck")
    check("Dockerfile.dev" in compose and "samurai-dev:" in compose,
          "Compose no configura el servicio de desarrollo")
    check('127.0.0.1:5127:5127' in compose,
          "La aplicacion solo debe exponer localhost:5127 en el host")
    check('DOTNET_USE_POLLING_FILE_WATCHER: "1"' in compose,
          "Falta polling para volumentes montados")
    check("no-new-privileges:true" in compose and re.search(r"cap_drop:\s*\n\s*- ALL", compose) is not None,
          "Faltan restricciones basicas del contenedor")
    check("healthcheck:" in compose and "--no-launch-profile" in compose,
          "Falta comprobacion HTTP o inicio sin launch profile")
    check('env_file:' not in compose and 'privileged: true' not in compose,
          "No se admiten env_file ni contenedores privilegiados")
    check(dc.get("dockerComposeFile") == "../compose.dev.yaml"
          and dc.get("service") == "samurai-dev"
          and dc.get("workspaceFolder") == "/workspace",
          "Dev Container debe reutilizar Compose y el mismo workspace")
    check(dc.get("remoteUser") == "app", "Dev Container debe ejecutarse como usuario app")
    check(5127 in dc.get("forwardPorts", []), "Dev Container no redirige el puerto 5127")
    check(all(cmd in script for cmd in ("up)", "down)", "local)", "check)", "test)", "scan)", "smoke)")),
          "El script de ayuda no tiene todos los comandos")
    check("trivy image --scanners vuln --severity HIGH,CRITICAL --exit-code 1" in script,
          "Falta escaneo opcional de vulnerabilidades altas y criticas de la imagen")
    check("docker compose -f compose.dev.yaml" in script,
          "El script debe usar compose.dev.yaml")
    check("!.env.example" not in ignore,
          "No debe existir una excepcion Git para archivos de ejemplo de secretos")
    check(all(item in ignore for item in ("**/obj/", "**/bin/", ".env.*", "*.pfx")),
          "Faltan exclusiones de artefactos o credenciales en Git")
    check(all(item in dockerignore for item in (".git/", "**/obj/", ".env.*", "*.pfx")),
          "Faltan exclusiones de Docker build context")
    check("npm" not in script.lower() and "php" not in script.lower(),
          "El entorno no debe introducir un segundo stack web")

    # Sintaxis Bash; no ejecuta ni requiere Docker.
    try:
        # Utilizar una ruta relativa: Python en Windows produce C:\dev\...
        # y Git Bash interpreta las barras invertidas como caracteres de escape.
        # cwd=ROOT conserva compatibilidad con Windows, Linux y macOS.
        result = subprocess.run(
            ["bash", "-n", "tools/dev.sh"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        check(result.returncode == 0, f"Sintaxis Bash invalida: {result.stderr.strip()}")
    except FileNotFoundError:
        print("NOTA: bash -n no disponible; valida en Git Bash.")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print("PASS: etapa 4 valida (Docker, Dev Container, Git, scripts y seguridad basica).")
    print("NOTA: aun es obligatorio probar Docker Compose, build, tests y HTTP en Windows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
