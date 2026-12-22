# Control de copyright musical · Smartbrand

Proyecto interno de Smartbrand (sb) para todas las cuentas. Criterios: Marc y Enric. Desarrollo: Josu.

## Qué es
Validar la música de lo que se publica en redes con ACRCloud (huella y perfil melódico), una vez por pieza, sin cambiar la forma de trabajar del equipo: un paso más dentro de los workflows de Bunny que ya existen en n8n (el del validador de cliente y el de programar por Zernio). Música OK: todo sigue igual. Música NO OK: el ítem pasa a «Música NO OK» en «Estatus interno», con nota y aviso en Discord `#avisos-n8n`. Lo publicado sin validador ni Zernio se comprueba a posteriori. Entrega para n8n y cómo ponerla en marcha: `musica/README.md`. Generador: `musica/gen_musica.py` (regenerar con `python3 musica/gen_musica.py` y probar con `node tests/test_musica.js` antes de importar). Acta del 16-12: `musica/reunion_2026-12-16.md`. Esquema: `musica/esquema_validacion_musica.html`.

## Al empezar una sesión
1. Leer `docs/ESTADO.md` y la última entrada de `docs/BITACORA.md`. Trabajar en una rama de la sesión y juntarla a `main` al cerrar.
2. Al terminar: actualizar `docs/ESTADO.md` (fecha real), la bitácora, el ítem de Monday «Control de copyright musical // sb» (Portfolio 18402480506, ítem 13819531627), commit y juntar a `main`.

## Reglas
- No se altera la forma de trabajar del equipo más de lo imprescindible. Diseño no entra en los Content Hub (trabaja en su tablero espejo).
- Monday: el workflow solo escribe «Estatus interno» (etiqueta «Música NO OK») y notas en el ítem; «Status» no se toca. Sin columnas nuevas. n8n: credenciales con nombre, nunca claves en el repo.
- Sprints con entregable en Monday «Herramientas IA | Tareas» (18403129565).
- Idioma de todo: castellano.
