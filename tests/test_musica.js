// Ejecuta el código de los nodos del workflow común y del paso de música con respuestas simuladas de ACRCloud y Monday.
// Uso: node tests/test_musica.js   (antes: python3 musica/gen_musica.py). No toca ACRCloud, Monday ni Discord.
const CFG = require('../musica/config.json');
const W = require('../musica/sb_Musica_validacion.json');
const P = require('../musica/paso_musica_bunny.json');
const nodo = (wf, n) => { const x = wf.nodes.find(y => y.name === n); if (!x) throw new Error('no existe el nodo ' + n); return x; };
let fallos = 0;
const ok = (cond, msg) => { if (cond) console.log('  ✓', msg); else { fallos++; console.log('  ✗ FALLO:', msg); } };

// --- mini n8n: ejecuta un nodo Code con el contexto de otros nodos ya "ejecutados"
function ejecutar(wf, nombre, entrada, previos, runIndex) {
  const n = nodo(wf, nombre);
  const salidas = { ...previos };
  const ctx = (cur, idx) => ({
    $: nm => { if (!salidas[nm]) throw new Error(`el nodo «${nm}» no se ha ejecutado`); return { first: () => salidas[nm][0], all: () => salidas[nm], item: salidas[nm][Math.min(idx, salidas[nm].length - 1)] }; },
    $input: { first: () => cur[0], all: () => cur, item: cur[idx] },
    $json: cur[idx] ? cur[idx].json : {}
  });
  const fn = c => new Function('$', '$input', '$json', '$runIndex', n.parameters.jsCode)(c.$, c.$input, c.$json, runIndex);
  if (n.parameters.mode === 'runOnceForEachItem') return entrada.map((it, i) => fn(ctx(entrada, i))).filter(Boolean);
  return fn(ctx(entrada, 0));
}
// El JSON del repo no lleva containerId (se rellena al crear el contenedor): se simula uno en el código de los nodos.
for (const n of W.nodes.filter(x => x.type === 'n8n-nodes-base.code')) n.parameters.jsCode = n.parameters.jsCode.replace('"containerId": ""', '"containerId": "12345"');

const cancion = (title, artist, label, score, dur) => ({ offset: 0, played_duration: dur, type: 'traverse', result: { title, artists: [{ name: artist }], label, score, external_ids: { isrc: 'ES1234567890' } } });
const cover = (title, artist, label, dur) => ({ offset: 0, played_duration: dur, type: 'traverse', engine_type: '2', result: { title, artists: [{ name: artist }], label, external_ids: {} } });
const CDN = 'https://smartbrand-late.b-cdn.net/Editorial-Planeta-LATE/';

// ================================================================ WORKFLOW COMÚN
console.log('\n== Preparar');
const entrada = [
  { json: { mondayBoardId: '1846430094', mondayItemId: '101', mondayItemName: 'Reel novedad', urlBunnyMedia: 'x', urlsVideo: [CDN + 'Reel-novedad/reel.mp4?v=1'] } },
  { json: { mondayBoardId: '1846430094', mondayItemId: '102', mondayItemName: 'Carrusel', urlsVideo: [] } },
  { json: { mondayBoardId: '1846430094', mondayItemId: '103', mondayItemName: 'Dos vídeos', urlsVideo: [CDN + 'Dos/a.mp4', CDN + 'Dos/portada.jpg', CDN + 'Dos/b.MOV'] } },
  { json: { mondayBoardId: '1846430094', mondayItemId: '104', urlVideo: CDN + 'Suelto/v.webm' } }
];
const prep = ejecutar(W, 'Preparar', entrada, {});
ok(prep.length === 5, `5 items: 1 + 0 + 2 + 1 vídeos (el ítem sin vídeo sale resuelto): ${prep.length}`);
const sinVideo = prep.find(x => x.json.mondayItemId === '102').json;
ok(!sinVideo.hayVideo && sinVideo.musica === 'OK' && sinVideo._idx === 1, 'ítem sin vídeo → OK directo, con su posición de entrada');
const v1 = prep.find(x => x.json.mondayItemId === '101').json;
ok(v1.hayVideo && v1._urlEnviar === CFG.acrcloud.host + '/api/fs-containers/12345/files' && v1._cuerpo.data_type === 'audio_url' && v1._cuerpo.url.endsWith('reel.mp4?v=1') && v1.urlBunnyMedia === 'x', 'URL de envío a ACRCloud con audio_url; conserva los campos de entrada');
ok(prep.filter(x => x.json.mondayItemId === '103').length === 2 && prep.filter(x => x.json.mondayItemId === '103').every(x => x.json._idx === 2), 'dos vídeos del mismo ítem (la imagen no cuenta; .MOV en mayúsculas sí)');
try { ejecutar(W, 'Preparar', [{ json: { urlsVideo: [] } }], {}); ok(false, 'sin mondayItemId debe fallar'); } catch (e) { ok(/mondayItemId/.test(e.message), 'sin mondayItemId para el workflow'); }
const conVideo = prep.filter(x => x.json.hayVideo);

console.log('\n== Anotar envío');
const envio = ejecutar(W, 'Anotar envío', [{ json: { data: { id: 'f-001', state: 0 } } }, { json: { error: 'Unauthenticated.' } }], { '¿Hay vídeo?': conVideo });
ok(!envio[0].json._listo && envio[0].json.acrFileId === 'f-001' && envio[0].json._urlResultado.endsWith('/fs-containers/12345/files/f-001'), 'id del archivo y URL del resultado');
ok(envio[1].json._listo && envio[1].json.estado === -9 && /no aceptó/.test(envio[1].json.detalle), 'respuesta sin id → resuelto como error: ' + envio[1].json.detalle);

console.log('\n== Comprobar estado');
const ctxEnvio = [envio[0]];
const estado = (resp, run) => ejecutar(W, 'Comprobar estado', [{ json: resp }], { 'Anotar envío': ctxEnvio }, run)[0].json;
let e = estado({ data: [{ state: 0 }] }, 0);
ok(!e._listo && e.intento === 1 && e.mondayItemId === '101', 'procesando → vuelve a esperar (intento 1)');
e = estado({ data: [{ state: 0 }] }, CFG.espera.maxIntentos - 1);
ok(e._listo && e.estado === -8 && /no terminó/.test(e.detalle), 'tras maxIntentos → resuelto como error de tiempo');
e = estado({ data: [{ state: 1, duration: 30, results: { music: [cancion('Blinding Lights', 'The Weeknd', 'Republic', 100, 28)] } }] }, 0);
ok(e._listo && e.estado === 1 && e.resultados.music.length === 1 && e.duracion === 30, 'listo con resultados');
e = estado({ data: [{ state: -1 }] }, 0);
ok(e._listo && e.estado === -1, 'sin resultados → listo');

console.log('\n== Evaluar');
const evaluar = (st, results, extra) => ejecutar(W, 'Evaluar', [{ json: { ...envio[0].json, _listo: true, estado: st, resultados: results, ...extra } }], {})[0].json;
let r = evaluar(1, { music: [cancion('Blinding Lights', 'The Weeknd', 'Republic', 100, 28)] });
ok(r.musica === 'NO OK' && r.cancion.titulo === 'Blinding Lights' && r.cancion.isrc && /28 s/.test(r.detalle), 'canción comercial → NO OK: ' + r.detalle);
r = evaluar(1, { music: [cancion('Sunny Days', 'Ooyy', 'Epidemic Sound', 95, 30)] });
ok(r.musica === 'OK' && /lista blanca/.test(r.detalle), 'sello Epidemic Sound → OK: ' + r.detalle);
r = evaluar(1, { music: [cancion('Sunny Days', 'Ooyy', 'Epidemic Sound', 95, 30), cancion('Blinding Lights', 'The Weeknd', 'Republic', 90, 12)] });
ok(r.musica === 'NO OK' && r.cancion.titulo === 'Blinding Lights', 'Epidemic + comercial → NO OK por la comercial');
r = evaluar(1, { music: [cancion('Ruido', 'X', 'Y', 72, 2)] });
ok(r.musica === 'OK' && /por debajo del umbral/.test(r.detalle), 'coincidencia corta y floja → OK: ' + r.detalle);
r = evaluar(1, { music: [cancion('Ruido', 'X', 'Y', 90, 3)] });
ok(r.musica === 'OK', `score alto pero ${3} s (< ${CFG.acrcloud.duracionMinimaSeg} s) → OK`);
r = evaluar(1, { cover_songs: [cover('Shape of You', 'Ed Sheeran', 'Asylum', 20)] });
ok(r.musica === 'NO OK' && r.cancion.tipo === 'melodía' && r.cancion.score === null, 'melodía (cover) → NO OK: ' + r.detalle);
r = evaluar(1, { music: [], cover_songs: [] });
ok(r.musica === 'OK', 'listo sin coincidencias → OK');
r = evaluar(-1, null);
ok(r.musica === 'OK' && /no reconoce/.test(r.detalle), 'estado -1 → OK');
r = evaluar(-2, null);
ok(r.musica === 'OK' && /sin audio|no tiene audio/.test(r.detalle), 'estado -2 (sin audio) → OK');
r = evaluar(-3, null);
ok(r.musica === 'ERROR' && /descargar/.test(r.detalle), 'estado -3 → ERROR');
r = evaluar(-8, null, { detalle: 'ACRCloud no terminó en 300 s' });
ok(r.musica === 'ERROR' && /no terminó/.test(r.detalle), 'tiempo agotado → ERROR');
r = evaluar(-9, null, { detalle: 'ACRCloud no aceptó la URL' });
ok(r.musica === 'ERROR', 'URL no aceptada → ERROR');

console.log('\n== Resultado');
const evaluados = [
  { json: { ...conVideo[0].json, musica: 'NO OK', detalle: 'Suena X', cancion: { titulo: 'X' } } },              // 101
  { json: { ...conVideo[1].json, musica: 'OK', detalle: 'nada' } },                                                 // 103 a.mp4
  { json: { ...conVideo[2].json, musica: 'ERROR', detalle: 'no se pudo descargar' } },                             // 103 b.MOV
  { json: { ...conVideo[3].json, musica: 'OK', detalle: 'nada' } }                                                  // 104
];
const res = ejecutar(W, 'Resultado', [...evaluados, sinVideo && { json: sinVideo }], {});
ok(res.length === 4 && res.map(x => x.json.mondayItemId).join() === '101,102,103,104', 'un item por entrada, en el orden de entrada: ' + res.map(x => x.json.mondayItemId).join());
ok(res[0].json.musica === 'NO OK' && res[0].json.cancion.titulo === 'X' && res[0].json.urlBunnyMedia === 'x', 'el 101 sale NO OK con su canción y los campos de entrada');
ok(res[1].json.musica === 'OK' && res[1].json.videos.length === 1 && res[1].json.videos[0].url === '', 'el 102 (sin vídeo) sale OK');
ok(res[2].json.musica === 'ERROR' && res[2].json.videos.length === 2, 'el 103 (un OK y un ERROR) sale ERROR con sus dos vídeos');
ok(!('_idx' in res[0].json) && !('_urlEnviar' in res[0].json) && !('resultados' in res[0].json), 'sin campos internos en la salida');

// ================================================================ PASO DE MÚSICA (workflow de Bunny)
console.log('\n== Paso de música');
const clasificado = [
  { json: { mondayItemId: '101', mondayBoardId: '1846430094', urlBunnyMedia: CDN + 'Reel-novedad/reel.mp4?v=1, ' + CDN + 'Reel-novedad/portada.jpg?v=1', urlBunnyThumbnail: CDN + 'Reel-novedad/portada.jpg?v=1' } },
  { json: { mondayItemId: '102', mondayBoardId: '1846430094', urlBunnyMedia: CDN + 'Carrusel/1.jpg?v=1, ' + CDN + 'Carrusel/2.jpg?v=1', urlBunnyThumbnail: '' } }
];
const bp = ejecutar(P, 'Música · preparar', clasificado, {});
ok(bp[0].json.urlsVideo.length === 1 && bp[0].json.urlsVideo[0].endsWith('reel.mp4?v=1') && bp[0].json.mondayItemName === 'Reel-novedad', 'vídeos sacados de urlBunnyMedia y nombre de la carpeta: ' + bp[0].json.mondayItemName);
ok(bp[1].json.urlsVideo.length === 0 && bp[1].json.urlBunnyMedia === clasificado[1].json.urlBunnyMedia, 'carrusel sin vídeo; conserva urlBunnyMedia para «Preparar cambios para Monday»');
const salidaComun = ejecutar(W, 'Resultado', [
  { json: { ...ejecutar(W, 'Preparar', bp, {})[0].json, musica: 'NO OK', detalle: 'Suena «Blinding Lights» de The Weeknd (Republic) durante 28 s (huella, score 100)', cancion: { titulo: 'Blinding Lights', artista: 'The Weeknd', sello: 'Republic', score: 100, segundos: 28, tipo: 'huella', isrc: 'USUG11903267' } } },
  ejecutar(W, 'Preparar', bp, {})[1]
], {});
ok(salidaComun[1].json.musica === 'OK' && salidaComun[1].json.urlBunnyMedia === clasificado[1].json.urlBunnyMedia && salidaComun[1].json.urlBunnyThumbnail === '', 'lo que vuelve del workflow común sirve tal cual para «Preparar cambios para Monday»');
const noOk = ejecutar(P, 'Música · preparar NO OK', [salidaComun[0]], {});
const q = noOk[0].json.graphqlQuery.query;
ok(q.includes(`change_simple_column_value(board_id: 1846430094, item_id: 101, column_id: "${CFG.hub.columnaEstado}", value: "${CFG.hub.etiquetaNoOk}")`), 'NO OK → mutation con «Estatus interno» = «' + CFG.hub.etiquetaNoOk + '»');
ok(q.includes('create_update(item_id: 101') && q.includes('Blinding Lights') && q.includes('ISRC USUG11903267') && q.includes('cambiar la música'), 'nota en el ítem con la canción, el ISRC y qué hacer');
ok(/Música NO OK/.test(noOk[0].json.aviso) && noOk[0].json.aviso.includes(CFG.hub.nombre) && noOk[0].json.aviso.includes('pulses/101') && noOk[0].json.aviso.includes('Reel-novedad'), 'aviso de Discord con hub, pieza y enlace a Monday:\n' + noOk[0].json.aviso.replace(/^/gm, '      '));
const err = ejecutar(P, 'Música · preparar NO OK', [{ json: { ...salidaComun[0].json, musica: 'ERROR', detalle: 'ACRCloud no pudo descargar el vídeo', cancion: null } }], {});
ok(!err[0].json.graphqlQuery.query.includes('change_simple_column_value') && err[0].json.graphqlQuery.query.includes('create_update') && /sin comprobar/.test(err[0].json.aviso), 'ERROR → solo nota y aviso, sin cambiar el estado');
ok(!q.includes('text_mm1hj9q8') && !q.includes('URL valid. OK'), 'con NO OK no se escriben las URL ni se avanza el estado');
const ce = resp => ejecutar(P, 'Música · comprobar escritura', [{ json: resp }], { 'Música · preparar NO OK': noOk })[0].json;
ok(ce({ data: { e: { id: '101' }, u: { id: '999' } } }).escrito, 'escritura confirmada');
try { ce({ errors: [{ message: 'x' }] }); ok(false, 'error de Monday debe fallar'); } catch (x) { ok(/rechazó/.test(x.message), 'error de Monday → para el workflow'); }
try { ce({ data: { u: { id: '999' } } }); ok(false, 'sin confirmación del estado debe fallar'); } catch (x) { ok(/no confirmó el estado/.test(x.message), 'NO OK sin confirmación del estado → para el workflow'); }
ok(ejecutar(P, 'Música · comprobar escritura', [{ json: { data: { u: { id: '999' } } } }], { 'Música · preparar NO OK': err })[0].json.escrito, 'ERROR solo necesita la nota confirmada');

// ================================================================ ESTRUCTURA
console.log('\n== Estructura');
const conns = (wf, a) => (wf.connections[a] || { main: [] }).main.map(o => o.map(x => x.node));
ok(conns(W, '¿Hay vídeo?')[0].includes('ACRCloud · enviar URL') && conns(W, '¿Hay vídeo?')[1].includes('Unir'), 'sin vídeo va directo a Unir');
ok(conns(W, '¿Listo?')[0].includes('Evaluar') && conns(W, '¿Listo?')[1].includes('Esperar') && conns(W, 'Esperar')[0].includes('ACRCloud · resultado'), 'bucle de espera: ¿Listo? → Esperar → resultado');
ok(conns(W, '¿Resuelto al enviar?')[0].includes('Evaluar') && conns(W, '¿Resuelto al enviar?')[1].includes('Esperar'), 'si ACRCloud no acepta la URL no se espera');
ok(conns(W, 'Unir')[0].includes('Resultado') && W.nodes.filter(n => n.type === 'n8n-nodes-base.httpRequest').every(n => n.parameters.genericAuthType === 'httpBearerAuth'), 'ACRCloud con Bearer (credencial), Unir → Resultado');
ok(!/Bearer [A-Za-z0-9_\-]{20,}/.test(JSON.stringify(W)) && !/discord\.com\/api\/webhooks/.test(JSON.stringify(P)) && !/"token"\s*:\s*"[^"]+"/.test(JSON.stringify(W) + JSON.stringify(P)), 'sin tokens ni URL de webhook en los JSON');
ok(conns(P, '¿Música OK?').length === 2 && conns(P, '¿Música OK?')[0].length === 0 && conns(P, '¿Música OK?')[1].includes('Música · preparar NO OK'), 'la salida true de ¿Música OK? queda libre para conectarla a «Preparar cambios para Monday»');
ok(nodo(P, 'Música · avisar en Discord').parameters.authentication === 'webhook' && nodo(P, 'Música · comprobar').type === 'n8n-nodes-base.executeWorkflow', 'Discord por credencial de webhook; llamada al workflow común');
ok(nodo(W, 'Esperar').parameters.amount === CFG.espera.segundos, `espera de ${CFG.espera.segundos} s entre consultas`);

console.log(fallos ? `\n${fallos} fallos` : '\nTodos los casos cuadran');
process.exit(fallos ? 1 : 0);
