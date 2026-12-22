# Control de copyright musical · entrega para n8n

Qué hay aquí, cómo se genera y cómo se pone en marcha en un Content Hub. Diseño acordado con Josu el 22-12-2026 (ver `docs/ESTADO.md`).

## Archivos
- `config.json`: la configuración. Hub del piloto (tablero, columna de estado, etiqueta «Música NO OK»), ACRCloud (región, contenedor, umbrales, lista blanca), espera y extensiones de vídeo. Sin secretos.
- `gen_musica.py`: el generador. Lee `config.json` y escribe los dos JSON de abajo.
- `sb_Musica_validacion.json`: el workflow común «sb · Música · validación». Se importa una vez y sirve para todos los hubs.
- `paso_musica_bunny.json`: el paso de música que se pega dentro del workflow de Bunny del hub (el del validador o el de programar).
- `../tests/test_musica.js`: pruebas simuladas de los nodos (sin tocar ACRCloud, Monday ni Discord).
- `../scripts/prueba_acrcloud.py`: la primera prueba real con ACRCloud sin n8n (crear el contenedor, mandar los seis audios y ver qué decidiría el workflow con el mismo criterio). Token en la variable de entorno `ACRCLOUD_TOKEN`; con `--simular` funciona sin red.

Cada cambio se regenera y se prueba antes de importar:

```bash
python3 musica/gen_musica.py
```

```bash
node tests/test_musica.js
```

## Cómo funciona
1. El workflow de Bunny del hub (hoy: consulta Monday por horario, sube las piezas de Drive a Bunny y escribe las URL y el estado) gana un paso entre «Clasificar y agrupar URLs» y «Preparar cambios para Monday».
2. Ese paso llama al workflow común con un item por ítem de Monday y las URL de vídeo que acaban de subirse a Bunny.
3. El workflow común manda cada URL a ACRCloud (File Scanning, huella + melodía), espera el resultado y devuelve por ítem: `musica` = OK, NO OK o ERROR, con `detalle` y `cancion`.
4. OK: el workflow de Bunny sigue como hoy. Piezas sin vídeo: OK sin pasar por ACRCloud.
5. NO OK: no se escriben las URL ni avanza el estado. «Estatus interno» pasa a «Música NO OK», se deja una nota en el ítem con la canción (título, artista, sello, ISRC) y se avisa en Discord #avisos-n8n. Diseño cambia la música y Social vuelve a poner el estado anterior; en el siguiente pase se vuelve a subir y comprobar.
6. ERROR (ACRCloud no pudo descargar el vídeo o no terminó): solo nota y aviso. El ítem se queda como está y se reintenta en el siguiente pase.

Criterio de NO OK: una canción reconocida con score ≥ 80 que suene ≥ 5 s, o una coincidencia de melodía ≥ 5 s. El sello «Epidemic Sound» se da por bueno (lista blanca). Los umbrales y la lista están en `config.json` y se ajustan con la prueba de los seis audios.

## Puesta en marcha en un hub
Antes:
- ACRCloud: cuenta, token de la consola y un contenedor de File Scanning (región eu-west-1, motor huella + melodía). El id del contenedor va en `config.json` → `acrcloud.containerId`; después, regenerar.
- Monday: la etiqueta «Música NO OK» tiene que existir en «Estatus interno» del Content Hub.
- n8n, credenciales: Bearer Auth «ACRCloud Console API» (el token) y Discord Webhook «Discord #avisos-n8n» (la URL del webhook del canal). Nunca en el repo ni en el chat.

Pasos:
1. Importar `sb_Musica_validacion.json`. En los nodos «ACRCloud ·» elegir la credencial. Activarlo.
2. Abrir el workflow de Bunny del hub (en el piloto, «EP - Workflow Bunny Validación»). Pegar en el lienzo el contenido de `paso_musica_bunny.json` (copiar el JSON, Ctrl+V sobre el lienzo).
3. Hacer dos conexiones a mano: «Clasificar y agrupar URLs» → «Música · preparar» (y quitar la conexión directa que iba a «Preparar cambios para Monday»); «¿Música OK?» salida true → «Preparar cambios para Monday».
4. En «Música · comprobar» elegir el workflow «sb · Música · validación»; en «Música · escribir en Monday» la credencial de Monday; en «Música · avisar en Discord» la credencial del webhook.
5. Probar con una pieza real en «Por Validar Cliente»: una con música libre (sigue como hoy) y otra con una canción comercial (queda en «Música NO OK», con nota y aviso).

Para otro hub: cambiar `hub` en `config.json` (nombre, tablero, columna de estado, workflow de Bunny), regenerar y repetir los pasos 2 a 5. Si el hub programa por Zernio, el mismo paso se pega también en su «Workflow Monday-Bunny» (ítems en «Listo para programar»).

## Primera prueba real (seis audios)
Con el token de la consola en el entorno:

```bash
ACRCLOUD_TOKEN=… python3 scripts/prueba_acrcloud.py --crear-contenedor
```

```bash
ACRCLOUD_TOKEN=… python3 scripts/prueba_acrcloud.py --contenedor ID --url https://…/pieza1.mp4 --archivo /ruta/pista.mp3
```

Conviene que entre los seis haya: una pista de Magnific, una de Epidemic vía Veed, una canción comercial, una versión o cover, un vídeo sin música y uno con música muy corta. Con el resultado se ajustan `umbralScore`, `duracionMinimaSeg` y `listaBlancaSellos` en `config.json`, se regenera y se vuelve a pasar `node tests/test_musica.js`.

Si el nodo «Música · comprobar» pide un mapeo de entradas al elegir el workflow, dejarlo en «Accept all data» (el workflow común recibe los items tal cual).

## Pendiente de la primera prueba real
- Confirmar que ACRCloud descarga las URL de Bunny tal cual (llevan `?v=…`).
- Ajustar umbrales y lista blanca con los seis audios de prueba.
- Ver cuánto tarda ACRCloud por vídeo para afinar la espera (20 s × 15 intentos como máximo).
