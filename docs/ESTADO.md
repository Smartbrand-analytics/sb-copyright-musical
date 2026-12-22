# Estado · Control de copyright musical

Última actualización: 22-12-2026 (Josu con Claude Code). Repositorio creado el 17-12; antes vivía como rama suelta en `quadis-social-ads`.

## Dónde estamos
- 21-12: Marc publica el flujo de 8 pasos con responsables y quita la validación manual previa: **una sola pasada automática por pieza**. 22-12: el trabajo está desglosado en tareas con entregable en «Herramientas IA | Tareas» (sprints «Copyright 1» y «Copyright 2»).
- **Decidido el 22-12 (Josu), afinado por la tarde: tres casos.** Con validador de cliente, la música se comprueba antes de mostrar la pieza al cliente (ítems en «Por Validar Cliente»). Sin validador, antes de programar en Zernio (ítems en «Listo para programar»). Sin ninguna de las dos, a posteriori con los avisos de Zernio.
- **Cómo (acordado con Josu):** un paso más dentro de los workflows de Bunny que ya existen en n8n (el del validador y el de Monday→Bunny de programar), después de subir el vídeo y antes de escribir las URL y cambiar el estado. Ese paso llama a un workflow común «sb · Música · validación» (URL del vídeo en Bunny → ACRCloud → OK / NO OK). Música OK: todo sigue como hoy. Música NO OK: no se escriben las URL, «Estatus interno» pasa a **«Música NO OK»** (etiqueta nueva, la añade Josu), nota en el ítem con la canción detectada y aviso en Discord #avisos-n8n; Diseño cambia la música y Social vuelve a poner el estado de antes. Sin columnas nuevas, sin consultas extra a Monday ni webhook. Lista blanca: sello «Epidemic Sound» = OK automático (a confirmar en la prueba con los seis audios). **Sin excepción manual (Josu, 22-12): si salta NO OK se cambia la canción, siempre.** El chequeo previo solo ve la música pegada en el archivo; la de las bibliotecas de Instagram y TikTok se añade al publicar y la cubre la política del equipo. Las piezas que pasan por validador y luego por Zernio se comprueban dos veces (asumido). Dónde recoge el equipo el ID de la canción queda fuera de alcance por ahora.
- Comprobado en n8n el 22-12: todos los procesos actuales consultan Monday por horario (ninguno usa webhook de Monday) y filtran por «Estatus interno». Editorial Planeta tiene validador pero no workflow Monday→Zernio: el piloto cubre «antes del validador»; «antes de programar» se prueba en otro hub (PDL o Daitsu) al replicar.
- Orden de construcción: clave y contenedor de ACRCloud (Josu) → primera comprobación real con seis audios y umbrales → workflow común + paso en «EP - Workflow Bunny Validación» → piloto en Planeta → ruta C (Zernio, lo publicado en la app) → resto de Content Hubs → ruta opcional de la pista suelta.
- Esquema del proceso (v2, estilo corporativo) y configuración inicial hechos (16-12). Reunión con Marc y Enric el 16-12: la ruta principal es el vídeo final (B); la pista IA (A) es opcional; TikTok solo con música IA propia; etiquetado IA como paso aparte.
- Sin construir: workflow común de validación en n8n (ACRCloud), paso en los workflows de Bunny, etiqueta «Música NO OK», aviso en Discord.

## Pendiente
- El token del webhook ya no está en el repo (es público): se guarda en n8n.
- Marc y Enric: owners de cada entrada (A diseño, C social; B por definir).
- Comprobar si recortar la pista fuera de Magnific invalida la cobertura. Revisado el 18-12 (ver bitácora): ni las fuentes públicas ni las páginas de Magnific que salen en búsquedas dicen nada sobre editar o recortar la pista; el texto oficial («Términos para productos de IA») no se pudo leer desde la sesión. Mientras no se confirme, **se saca la pista con la duración exacta y no se edita** (provisional).
- Dónde deja diseño el ID de la pista y quién lo copia al Content Hub (fuera de alcance por ahora, decisión de Josu del 22-12).
- Clave de ACRCloud como credencial de n8n.
