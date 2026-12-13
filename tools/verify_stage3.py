#!/usr/bin/env python3
"""Preflight estructural de SAMURAI Etapa 3, sin paquetes externos.

No equivale a compilar .NET ni a pasar la auditoria de NuGet.
"""
from pathlib import Path
import json
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "Samurai.Web"


def contents(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def main() -> int:
    problems: list[str] = []
    required = [
        "Samurai.Web/Theming/SamuraiTheme.cs",
        "Samurai.Web/wwwroot/css/samurai-mud.css",
        "Samurai.Web/Program.cs",
        "Samurai.Web/_Imports.razor",
        "Samurai.Web/Layout/MainLayout.razor",
        "Samurai.Web/Pages/Home.razor",
        "Samurai.Web/Pages/Status.razor",
        "Samurai.Web/Pages/NotFound.razor",
        "Samurai.Web/wwwroot/index.html",
        "Samurai.Web/wwwroot/images/samurai-logo.svg",
        "assets/samurai-logo.svg",
        "docs/ETAPA_03.md",
    ]
    for p in required:
        if not (ROOT / p).is_file():
            problems.append(f"Falta el archivo: {p}")
    if problems:
        for p in problems:
            print("ERROR:", p)
        return 1

    packages = ET.parse(ROOT / "Directory.Packages.props").getroot()
    versions = {p.get("Include"): p.get("Version") for p in packages.findall(".//PackageVersion")}
    for pkg, version in {
        "MudBlazor": "9.15.0",
        "Microsoft.AspNetCore.Components.WebAssembly": "10.0.16",
        "Microsoft.AspNetCore.Components.WebAssembly.DevServer": "10.0.16",
    }.items():
        if versions.get(pkg) != version:
            problems.append(f"Paquete/version incorrecta: {pkg} (esperado {version})")

    project = ET.parse(ROOT / "Samurai.Web/Samurai.Web.csproj").getroot()
    pkg_refs = {p.get("Include"): p for p in project.findall(".//PackageReference")}
    if "MudBlazor" not in pkg_refs:
        problems.append("Falta PackageReference de MudBlazor en Samurai.Web")
    if any("Version" in p.attrib for p in pkg_refs.values()):
        problems.append("Las versiones deben residir solo en Directory.Packages.props")

    sdk = json.loads(contents("global.json"))["sdk"]
    if sdk.get("version") != "10.0.404" or sdk.get("rollForward") != "latestPatch":
        problems.append("SDK global.json inesperado; preservar banda 10.0.4xx y rollForward")

    program = contents("Samurai.Web/Program.cs")
    imports = contents("Samurai.Web/_Imports.razor")
    layout = contents("Samurai.Web/Layout/MainLayout.razor")
    home = contents("Samurai.Web/Pages/Home.razor")
    status = contents("Samurai.Web/Pages/Status.razor")
    missing = contents("Samurai.Web/Pages/NotFound.razor")
    theme = contents("Samurai.Web/Theming/SamuraiTheme.cs")
    css = contents("Samurai.Web/wwwroot/css/samurai-mud.css")
    host = contents("Samurai.Web/wwwroot/index.html")
    props = contents("Directory.Build.props")

    checks = [
        ("builder.Services.AddMudServices()" in program, "No se registraron servicios MudBlazor"),
        ("@using MudBlazor" in imports, "Falta import global de componentes MudBlazor"),
        ("@using Samurai.Web.Theming" in imports, "Falta import global del tema"),
        (layout.count("<MudThemeProvider") == 1, "Debe existir un unico MudThemeProvider"),
        ("Theme=\"@SamuraiTheme.Default\"" in layout, "El layout no aplica el tema SamuraiTheme"),
        ("IsDarkMode=\"true\"" in layout, "Falta activar modo oscuro"),
        ("ObserveSystemDarkModeChange=\"false\"" in layout, "El modo oscuro debe permanecer fijo en esta etapa"),
        (all(f"<{tag}" in layout for tag in ("MudPopoverProvider", "MudDialogProvider", "MudSnackbarProvider", "MudLayout", "MudAppBar", "MudMainContent", "MudButton")), "Faltan proveedores o componentes de layout MudBlazor"),
        ('<main id="main-content"' in layout and 'class="skip-link"' in layout, "Falta landmark principal o enlace de accesibilidad"),
        ("new PaletteDark" in theme and "#D34F48" in theme and "#E5B971" in theme, "Paleta samurai incompleta"),
        ('src="images/samurai-logo.svg"' in layout and 'src="images/samurai-logo.svg"' in home, "No se reutiliza el logo existente"),
        ('@page "/"' in home and '@page "/estado"' in status and '@page "/not-found"' in missing, "Rutas incompletas"),
        (all(x in home for x in ("<MudButton", "<MudCard", "<MudAlert", "@ProjectDefinition.AcademicLevels", "@ProjectDefinition.ProfessionalClans")), "Inicio sin componentes MudBlazor o contadores de dominio"),
        ("<MudPaper" in status and "<MudButton" in missing, "Estado o NotFound no adaptados a MudBlazor"),
        ("@media (max-width: 650px)" in css and "prefers-reduced-motion" in css, "Falta estilo responsive o movimiento reducido"),
        ('<base href="/" />' in host, 'El base href debe permanecer en "/"'),
        ('href="_content/MudBlazor/MudBlazor.min.css"' in host, "Falta CSS de MudBlazor"),
        ('src="_content/MudBlazor/MudBlazor.min.js"' in host, "Falta script interno de MudBlazor"),
        ('src="_framework/blazor.webassembly.js"' in host, "Falta el runtime de Blazor"),
        (not re.search(r'<script[^>]+src=["\']https?://', host, re.IGNORECASE), "No deben cargarse scripts externos"),
        ("NuGetAuditMode>all" in props and "NU1903" in props and "NU1904" in props, "Falta auditoria de dependencias transitivas"),
    ]
    for ok, msg in checks:
        if not ok:
            problems.append(msg)

    if (ROOT / "assets/samurai-logo.svg").read_bytes() != (WEB / "wwwroot/images/samurai-logo.svg").read_bytes():
        problems.append("El logo web no coincide byte a byte con el de la Etapa 1")

    if problems:
        for error in problems:
            print("ERROR:", error)
        return 1
    print("PASS: etapa 3 valida MudBlazor, paleta, layout, rutas, logo, y seguridad estructural.")
    print("NOTA: falta verificar build, test, NuGetAudit y navegador en Windows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
