# Bitácora · Control de copyright musical

## 22-12-2026 · Josu
- Leída la conversación de Marc del 21-12 en «Copyright | Establecer procesos…» (Promise & Progress, ítem 13694294901): flujo de 8 pasos con responsables (Diseño elige y monta; Social aprueba, programa y actúa; automático Bunny, Zernio y ACRCloud). **Marc quita la validación manual previa al montaje**: queda una sola pasada automática por pieza. Pendiente decidir cuándo (tarea nueva).
- Costes de ACRCloud rehechos con la tarifa de la consola copiada en el brief (3 $/1.000 peticiones + 80 % por el catálogo ACRCloud Music): entre 3 y 25 $/mes para 200 piezas, según duración y si huella y melodía cuentan aparte. La tarifa propia de File Scanning está detrás del login de la consola: apuntarla en la tarea de la clave.
- Zernio: `post.published` devuelve `publishedUrl` por red y el objeto `metadata` que se mande al crear el borrador (ahí irá el id del ítem de Monday); `post.external.created` llega hasta 90 minutos después de una publicación hecha en la app.
- **Seguridad**: el repositorio es público y `musica/config.json` llevaba el token del webhook. Retirado (nunca se usó); irá en n8n como variable o credencial.
- Tareas en «Herramientas IA | Tareas» (18403129565): cinco nuevas (decidir cuándo se valida, primera comprobación real con seis audios, piloto en Planeta, ruta B Bunny, ruta C Zernio), tres existentes reescritas (clave + contenedor + tarifa; workflow ruta A; replicar en el resto de Content Hubs) y respuesta en la de responsables.
- **Decidido (Josu): chequeo antes de programar vía Zernio con el vídeo en Bunny; a posteriori solo si se publica directamente en la app.** Tareas reordenadas: el workflow principal dispara en «Bunny OK»; la pista suelta en el Content Hub pasa a ruta opcional (prioridad baja).

## 18-12-2026 · Josu
- Licencia de la música de Magnific (tarea del sprint «Copyright 1»), según búsquedas (no se pudo abrir magnific.com desde la sesión: la red no lo permite):
  - Uso comercial en los planes de pago, si la suscripción está activa cuando se genera la pista. Los planes altos dicen «Commercial AI license + music rights» (las fuentes no coinciden en desde qué plan; la cuenta ai.design es Pro).
  - Modelos: ElevenLabs Music (hasta 3 min, con BPM y tonalidad) y Google Lyria (unos 30 s). Toda la música queda sujeta a los «Términos para productos de IA» de Magnific.
  - ElevenLabs excluye en todos sus planes cine, televisión, radio y videojuegos; las redes sociales no salen entre las exclusiones.
  - Magnific no garantiza la exclusividad ni la protección por derechos de autor de lo generado, y en los planes individuales no cubre reclamaciones.
  - **Sobre editar o recortar la pista fuera de Magnific: no hay nada publicado.** Provisional: sacar la pista con la duración exacta y no editarla; guardar el PDF de metadatos y el recibo. Para cerrarlo: leer los «Términos para productos de IA» o preguntar al soporte de Magnific.

## 17-12-2026 · Josu
- Repositorio propio. Traídos el esquema, la configuración y el acta del 16-12 desde la rama `claude/eager-euler-yimg0l` de `quadis-social-ads`.

## 16-12-2026 · Josu
- Configuración inicial del workflow (`musica/config.json`), esquema visual v2 con estilo corporativo y acta de la reunión con Marc y Enric.
