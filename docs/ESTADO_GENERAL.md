# Estado general del repositorio

> Movido desde `CLAUDE.md` el 21 dic de 2026: las líneas de estado que no son de una sola demo.

## Estado actual
- Demo de la PDA (codificación de material nuevo): cancelada el 14 nov (D-022). La PDA del ERP ya permite codificar; el problema es de adopción y va como propuesta de proceso. Solo hubo diseño y comprobaciones el 12 nov (D-019 a D-021); sin código. La regla 3 no cambia.
- Vídeos de 30 s de las tres demos hechos el 22 dic con HyperFrames, en `docs/videos/` (MP4, portada y versión animada WebP, porque GitHub no reproduce los MP4 del repositorio; los proyectos editables son locales). Pendiente: grabar, si se quiere, los largos con voz; medir el tiempo por hoja con hojas reales. Sigue abierto el caso 4: si la oficina conoce una devolución antes de registrarla.
- API keys de Odoo renovadas el 21 dic (D-048): una pareja (lectura y carga) por base, en `.env` sin sufijo (`motodemo`), con `_NEGATIVOS` (`motodemo02`) y con `_LLEGADAS` (`motodemo03`). Caducan el **21 dic de 2027**. Las seis anteriores se borraron el 22 dic. Para poder elegir «1 año» se subió a 365 días el tope del grupo «Role / User» en las tres bases; se queda así (decisión de Pau, 27 dic): Odoo solo escucha en este ordenador y los datos son ficticios.
- Repositorio preparado para publicar el 21 dic (D-044 y D-045): CLAUDE.md aligerado (el detalle de cada demo, en su `ESTADO.md`), perfil actualizado, revisión de privacidad y licencia de consulta en el README. Publicado el mismo día como repositorio público en GitHub (`pauumartiiin-bot/portfolio-logistica-ia`, solo `main`, D-047). El worktree y su rama, ya fusionada, se quitaron el mismo día en local, y `git-filter-repo` se desinstaló. El historial ya no tiene los dos rastros (D-046).
