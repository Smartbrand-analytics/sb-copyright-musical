# Estado · Control de copyright musical

Última actualización: 22-12-2026 (Josu con Claude Code). Repositorio creado el 17-12; antes vivía como rama suelta en `quadis-social-ads`.

## Dónde estamos
- 21-12: Marc publica el flujo de 8 pasos con responsables y quita la validación manual previa: **una sola pasada automática por pieza**. 22-12: el trabajo está desglosado en tareas con entregable en «Herramientas IA | Tareas» (sprints «Copyright 1» y «Copyright 2»).
- **Decidido el 22-12 (Josu): el chequeo se hace antes de programar vía Zernio, con el vídeo final en Bunny; si se publica directamente en la app, a posteriori con el aviso de Zernio.** La pista suelta adjunta en el Content Hub queda como ruta opcional.
- Orden de construcción: clave y contenedor de ACRCloud (Josu) → primera comprobación real con seis audios y umbrales → workflow (vídeo en Bunny → ACRCloud, antes de programar) → piloto en Planeta → ruta C (Zernio, lo publicado en la app) y ruta opcional de la pista suelta → resto de Content Hubs.
- Esquema del proceso (v2, estilo corporativo) y configuración inicial hechos (16-12). Reunión con Marc y Enric el 16-12: la ruta principal es el vídeo final (B); la pista IA (A) es opcional; TikTok solo con música IA propia; etiquetado IA como paso aparte.
- Sin construir: workflow de validación en n8n (ACRCloud), columna de check en los Content Hub, aviso en Discord.

## Pendiente
- El token del webhook ya no está en el repo (es público): se guarda en n8n.
- Marc y Enric: owners de cada entrada (A diseño, C social; B por definir).
- Comprobar si recortar la pista fuera de Magnific invalida la cobertura. Revisado el 18-12 (ver bitácora): ni las fuentes públicas ni las páginas de Magnific que salen en búsquedas dicen nada sobre editar o recortar la pista; el texto oficial («Términos para productos de IA») no se pudo leer desde la sesión. Mientras no se confirme, **se saca la pista con la duración exacta y no se edita** (provisional).
- Dónde deja diseño el ID de la pista y quién lo copia al Content Hub.
- Clave de ACRCloud como credencial de n8n.
