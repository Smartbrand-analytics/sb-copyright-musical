# Bitácora · Control de copyright musical

## 22-12-2026 · Josu
- Leída la conversación de Marc del 21-12 en «Copyright | Establecer procesos…» (Promise & Progress, ítem 13694294901): flujo de 8 pasos con responsables (Diseño elige y monta; Social aprueba, programa y actúa; automático Bunny, Zernio y ACRCloud). **Marc quita la validación manual previa al montaje**: queda una sola pasada automática por pieza. Pendiente decidir cuándo (tarea nueva).
- Costes de ACRCloud rehechos con la tarifa de la consola copiada en el brief (3 $/1.000 peticiones + 80 % por el catálogo ACRCloud Music): entre 3 y 25 $/mes para 200 piezas, según duración y si huella y melodía cuentan aparte. La tarifa propia de File Scanning está detrás del login de la consola: apuntarla en la tarea de la clave.
- Zernio: `post.published` devuelve `publishedUrl` por red y el objeto `metadata` que se mande al crear el borrador (ahí irá el id del ítem de Monday); `post.external.created` llega hasta 90 minutos después de una publicación hecha en la app.
- **Seguridad**: el repositorio es público y `musica/config.json` llevaba el token del webhook. Retirado (nunca se usó); irá en n8n como variable o credencial.
- Tareas en «Herramientas IA | Tareas» (18403129565): cinco nuevas (decidir cuándo se valida, primera comprobación real con seis audios, piloto en Planeta, ruta B Bunny, ruta C Zernio), tres existentes reescritas (clave + contenedor + tarifa; workflow ruta A; replicar en el resto de Content Hubs) y respuesta en la de responsables.
- **Decidido (Josu): chequeo antes de programar vía Zernio con el vídeo en Bunny; a posteriori solo si se publica directamente en la app.** Tareas reordenadas: el workflow principal dispara en «Bunny OK»; la pista suelta en el Content Hub pasa a ruta opcional (prioridad baja).
- **Afinado por la tarde (Josu): tres casos y un paso dentro de lo que ya existe.** Con validador, el chequeo va antes de mostrar la pieza al cliente («Por Validar Cliente»); sin validador, antes de programar en Zernio («Listo para programar»); sin ninguna de las dos, a posteriori. Comprobado en n8n que todos los procesos actuales consultan Monday por horario y filtran por «Estatus interno» (ningún webhook de Monday). En vez de un workflow que vigile Monday, el chequeo se mete como un paso más en los workflows de Bunny existentes (validador y programar), después de subir el vídeo y antes de escribir URL y estado, llamando a un workflow común «sb · Música · validación». Música OK: nada cambia. Música NO OK: no se escriben las URL y «Estatus interno» pasa a «Música NO OK» (etiqueta nueva), con nota en el ítem y aviso en Discord. Sin columnas nuevas. El ID de la canción queda fuera de alcance por ahora. Planeta no programa por Zernio: el piloto cubre solo el caso del validador. Tareas 13828306333 y 13851631347 reescritas con este diseño; decisión registrada en 13851625415.
- Planeta pregunta por correo cómo se verifica la música de las piezas y si se podría auditar con ACRCloud lo publicado en los dos últimos años. Valorado con Josu: la verificación automática aún no existe (en construcción, piloto a mediados de enero); la auditoría es viable con las URL de las publicaciones, pero cada aviso necesita revisión humana porque ACRCloud no distingue una canción de la biblioteca comercial de TikTok de una sin licencia. Pendiente: respuesta del equipo y, si se acepta, tarea aparte para la auditoría.
- **Decidido (Josu): sin excepción manual en el chequeo previo; si salta NO OK se cambia la canción.** Lista blanca del sello «Epidemic Sound» como OK automático, a confirmar en la prueba con los seis audios.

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
