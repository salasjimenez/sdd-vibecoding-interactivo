using MudBlazor;

namespace Samurai.Web.Theming;

/// <summary>
/// Tema visual centralizado. Una unica instancia de MudTheme para todo SAMURAI.
/// Modo oscuro fijo durante la Etapa 3; ajustes persistentes: Etapa 29.
/// </summary>
public static class SamuraiTheme
{
    public static MudTheme Default { get; } = new()
    {
        PaletteDark = new PaletteDark
        {
            Primary = "#D34F48",                 // Bermellon samurai
            PrimaryContrastText = "#FFFFFF",
            Secondary = "#E5B971",               // Oro apagado
            SecondaryContrastText = "#18120E",
            Tertiary = "#AEBFCE",
            Background = "#090E15",
            Surface = "#14202B",
            AppbarBackground = "#0B131D",
            AppbarText = "#F3F5F7",
            DrawerBackground = "#111B26",
            TextPrimary = "#F3F5F7",
            TextSecondary = "#B0BDCA",
            LinesDefault = "#2B3949",
            Divider = "#2B3949",
            Success = "#61B58A",
            Warning = "#E5B971",
            Error = "#ED766A"
        },
        LayoutProperties = new LayoutProperties
        {
            DefaultBorderRadius = "12px",
            AppbarHeight = "84px"
        },
        Typography = new Typography
        {
            Default = new DefaultTypography
            {
                FontFamily = ["Segoe UI", "Arial", "sans-serif"]
            }
        }
    };
}
