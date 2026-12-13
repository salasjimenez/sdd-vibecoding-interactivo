# SAMURAI — El dojo del código

Plataforma educativa gamificada para aprender programación e Ingeniería de Sistemas.
Arquitectura local-first: sin cuentas, rankings ni funcionalidades sociales.

**Estado actual:** Etapa 3 de 50 (base visual MudBlazor, no jugable).

## Arquitectura

- `Samurai.Web/`: sitio standalone Blazor WebAssembly + MudBlazor 9.15.0.
- `Samurai.Core/`: reglas y constantes del dominio.
- `Samurai.Tests/`: pruebas unitarias xUnit.
- `Samurai.Web/wwwroot/content/`: contenido JSON/Markdown futuro.
- `assets/samurai-logo.svg`: único logo fuente del proyecto; la copia de `Samurai.Web/wwwroot/images/` es idéntica.
- `tools/`: validadores de cada etapa.
- `docs/`: visión y documentación de entregas.

La Etapa 3 usa un tema oscuro centralizado en `Samurai.Web/Theming/SamuraiTheme.cs`.
El layout (`Samurai.Web/Layout/MainLayout.razor`) incluye los proveedores de MudBlazor y la cabecera de navegación.

## Requisitos

- Windows 10/11 y Git Bash (también puede usarse PowerShell).
- SDK .NET **10.0.404 o superior en el canal 10.0.4xx**. Recomendado: 10.0.405 por el parche 10.0.16 (diciembre de 2026).
- Conexión a internet solo para descargar dependencias en `dotnet restore`. Aún no es PWA/offline.
- Python 3 para ejecutar los validadores (sin instalar paquetes adicionales).

```bash
cd /c/dev/Samurai
dotnet --version
python tools/verify_stage1.py
python tools/verify_stage2.py
python tools/verify_stage2_polish.py
python tools/verify_stage3.py
dotnet restore Samurai.sln
dotnet build Samurai.sln -c Debug --no-restore
dotnet test Samurai.sln -c Debug --no-restore
dotnet package list Samurai.sln --vulnerable --include-transitive
dotnet run --project Samurai.Web --launch-profile http
```

Sitio: <http://localhost:5127/>. Estado: <http://localhost:5127/estado>.

**Seguridad:** NuGetAudit examina dependencias directas y transitivas. Avisos de severidad alta y crítica bloquean el build mediante `NU1903` / `NU1904`. No se incorporan secretos, scripts remotos ni telemetría propia.

**Git:** desarrollo individual directamente en `main`, solo después de pasar las comprobaciones. No crees ramas automáticamente ni uses `git push --force`.

## Qué NO incluye la etapa 3

Lecciones jugables, motor de progreso, inicio de sesión, XP, avatar, PWA, Pyodide, SQL o clanes interactivos. Estos elementos siguen el plan original de 50 etapas.

Consulta `docs/VISION_Y_ALCANCE.md`, `docs/ETAPA_02.md`, `docs/ETAPA_02_AJUSTES.md` y `docs/ETAPA_03.md`.
