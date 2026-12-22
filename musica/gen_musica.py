#!/usr/bin/env python3
"""Genera los JSON de n8n del control de copyright musical:
  - musica/sb_Musica_validacion.json  → workflow común «sb · Música · validación» (URL del vídeo en Bunny → ACRCloud → OK / NO OK / ERROR)
  - musica/paso_musica_bunny.json     → el paso de música para pegar en el workflow de Bunny del hub (validador o programar)
Toda la configuración sale de musica/config.json. Sin secretos: la clave de ACRCloud y el webhook de Discord son credenciales de n8n.
Uso: python3 musica/gen_musica.py   (después: node tests/test_musica.js)
"""
import json, uuid, os

AQUI = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(AQUI, "config.json")))
HUB = CFG["hub"]
CFG_JS = json.dumps({k: CFG[k] for k in ("acrcloud", "espera", "video")}, ensure_ascii=False)


def js(texto):
    """Incrusta la configuración en el código de un nodo."""
    return texto.replace("__CFG__", CFG_JS)


# ---------------------------------------------------------------- workflow común
JS_ENTRADA_PRUEBA = r"""
// Solo para probar a mano: cambia la URL por un vídeo público (Bunny) y ejecuta el workflow.
return [{ json: { mondayBoardId: '%(board)s', mondayItemId: '0', mondayItemName: 'Prueba manual', urlsVideo: ['https://CAMBIAR-POR-UN-VIDEO.mp4'] } }];
""" % {"board": HUB["boardId"]}

JS_PREPARAR = r"""
// Una entrada por ítem de Monday: { mondayBoardId, mondayItemId, mondayItemName?, urlsVideo: [...] } (o urlVideo suelto).
// Sale un item por vídeo a comprobar; los ítems sin vídeo salen ya resueltos como OK. _idx guarda el orden de entrada.
const CFG = __CFG__;
const ext = u => ((u || '').split('?')[0].split('#')[0].split('.').pop() || '').toLowerCase();
const esVideo = u => CFG.video.extensiones.includes(ext(u));
if (!CFG.acrcloud.containerId) throw new Error('Música: falta acrcloud.containerId en el nodo Config (musica/config.json)');
const out = [];
$input.all().forEach((it, i) => {
  const j = it.json || {};
  const urls = Array.isArray(j.urlsVideo) ? j.urlsVideo : (j.urlVideo ? [j.urlVideo] : []);
  const videos = urls.map(u => String(u || '').trim()).filter(Boolean).filter(esVideo);
  const base = { ...j, _idx: i, mondayItemId: String(j.mondayItemId || ''), mondayItemName: j.mondayItemName || '' };
  if (!base.mondayItemId) throw new Error('Música: falta mondayItemId en la entrada ' + (i + 1));
  if (!videos.length) { out.push({ json: { ...base, hayVideo: false, urlVideo: '', musica: 'OK', detalle: 'Sin vídeo: no hay música que comprobar' } }); return; }
  for (const u of videos) {
    const nombre = decodeURIComponent(u.split('?')[0].split('/').pop() || 'video');
    out.push({ json: { ...base, hayVideo: true, urlVideo: u, nombreVideo: nombre,
      _urlEnviar: CFG.acrcloud.host.replace(/\/$/, '') + '/api/fs-containers/' + CFG.acrcloud.containerId + '/files',
      _cuerpo: { data_type: 'audio_url', url: u, name: base.mondayItemId + '_' + nombre } } });
  }
});
return out;
"""

JS_ANOTAR_ENVIO = r"""
// Respuesta de ACRCloud al enviar la URL: { data: { id, state: 0, ... } }. Guarda el id para ir a buscar el resultado.
const CFG = __CFG__;
const ctx = $('¿Hay vídeo?').item.json;
const r = $json || {};
const id = r.data && r.data.id;
if (!id) return { json: { ...ctx, acrFileId: '', _listo: true, estado: -9, resultados: null, detalle: 'ACRCloud no aceptó la URL: ' + JSON.stringify(r).slice(0, 300) } };
return { json: { ...ctx, acrFileId: id, _listo: false, _urlResultado: CFG.acrcloud.host.replace(/\/$/, '') + '/api/fs-containers/' + CFG.acrcloud.containerId + '/files/' + id } };
"""

JS_COMPROBAR_ESTADO = r"""
// Resultado de ACRCloud: { data: [{ state, results }] }. state 0 = aún procesando (vuelve a esperar), 1 = hay resultados,
// -1 = sin coincidencias, -2 = el archivo no tiene audio válido, -3 = no se pudo descargar. Tras maxIntentos se da por ERROR.
const CFG = __CFG__;
const ctx = $('Anotar envío').item.json;
const intento = (typeof $runIndex === 'number' ? $runIndex : 0) + 1;
const r = $json || {};
const d = Array.isArray(r.data) ? r.data[0] : (r.data || r);
const estado = d && typeof d.state === 'number' ? d.state : null;
if (estado === 0 || estado === null) {
  if (intento >= CFG.espera.maxIntentos) return { json: { ...ctx, _listo: true, estado: -8, resultados: null, detalle: 'ACRCloud no terminó en ' + (CFG.espera.maxIntentos * CFG.espera.segundos) + ' s' } };
  return { json: { ...ctx, _listo: false, intento } };
}
return { json: { ...ctx, _listo: true, estado, resultados: (d && d.results) || null, duracion: d && d.duration } };
"""

JS_EVALUAR = r"""
// Decide por vídeo: OK, NO OK o ERROR. NO OK si hay una canción reconocida con score ≥ umbral y duración ≥ mínima,
// o una coincidencia de melodía (cover) con duración ≥ mínima. Los sellos de la lista blanca (Epidemic Sound) se dan por buenos.
const CFG = __CFG__;
const j = $json;
const nombreDe = x => Array.isArray(x) ? x.map(a => a && a.name).filter(Boolean).join(', ') : '';
const describir = res => `«${res.title || '?'}» de ${nombreDe(res.artists) || '?'}` + (res.label ? ` (${res.label})` : '');
const enListaBlanca = res => CFG.acrcloud.listaBlancaSellos.some(s => (res.label || '').toLowerCase().includes(s.toLowerCase()));
const salida = (musica, detalle, cancion) => ({ json: { ...j, musica, detalle, cancion: cancion || null } });

if (j.estado === -1) return salida('OK', 'ACRCloud no reconoce ninguna canción');
if (j.estado === -2) return salida('OK', 'El vídeo no tiene audio que analizar');
if (j.estado === -3) return salida('ERROR', 'ACRCloud no pudo descargar el vídeo: ' + j.urlVideo);
if (j.estado !== 1) return salida('ERROR', j.detalle || ('ACRCloud devolvió el estado ' + j.estado));

const R = j.resultados || {};
const min = CFG.acrcloud.duracionMinimaSeg;
const huellas = (R.music || []).filter(m => m && m.result && (m.result.score || 0) >= CFG.acrcloud.umbralScore && (m.played_duration || 0) >= min);
const melodias = (R.cover_songs || []).filter(m => m && m.result && (m.played_duration || 0) >= min);
const todas = [...huellas.map(m => ({ ...m, tipo: 'huella' })), ...melodias.map(m => ({ ...m, tipo: 'melodía' }))];
if (!todas.length) return salida('OK', 'Sin coincidencias relevantes (hay ' + ((R.music || []).length + (R.cover_songs || []).length) + ' por debajo del umbral)');
const malas = todas.filter(m => !enListaBlanca(m.result));
if (!malas.length) return salida('OK', 'Sello en lista blanca: ' + describir(todas[0].result));
const peor = malas.sort((a, b) => (b.played_duration || 0) - (a.played_duration || 0))[0];
const res = peor.result;
const cancion = { titulo: res.title || '', artista: nombreDe(res.artists), sello: res.label || '', score: res.score || null, segundos: Math.round(peor.played_duration || 0), tipo: peor.tipo, isrc: (res.external_ids || {}).isrc || '' };
return salida('NO OK', `Suena ${describir(res)} durante ${cancion.segundos} s (${peor.tipo}` + (res.score ? `, score ${res.score}` : '') + ')', cancion);
"""

JS_RESULTADO = r"""
// Junta las dos ramas (sin vídeo y evaluados) y devuelve UN item por entrada, en el orden de entrada.
// El resultado del ítem es el peor de sus vídeos: NO OK > ERROR > OK. Conserva los campos de entrada para el workflow que llama.
const orden = ['OK', 'ERROR', 'NO OK'];
const porIdx = {};
for (const it of $input.all()) {
  const j = it.json;
  if (j._idx === undefined) continue;
  const g = porIdx[j._idx] = porIdx[j._idx] || { ...j, videos: [] };
  g.videos.push({ url: j.urlVideo || '', musica: j.musica, detalle: j.detalle, cancion: j.cancion || null });
  if (orden.indexOf(j.musica) > orden.indexOf(g.musica)) { g.musica = j.musica; g.detalle = j.detalle; g.cancion = j.cancion || null; }
}
return Object.keys(porIdx).map(Number).sort((a, b) => a - b).map(i => {
  const g = porIdx[i];
  const { _idx, _urlEnviar, _cuerpo, _urlResultado, _listo, hayVideo, urlVideo, nombreVideo, estado, resultados, intento, duracion, ...resto } = g;
  return { json: { ...resto, musica: g.musica, detalle: g.detalle, cancion: g.cancion || null, videos: g.videos } };
});
"""

# ---------------------------------------------------------------- paso para el workflow de Bunny del hub
JS_B_PREPARAR = r"""
// Entrada: la salida de «Clasificar y agrupar URLs» (un item por ítem de Monday: mondayItemId, mondayBoardId, urlBunnyMedia, urlBunnyThumbnail).
// Saca las URL de vídeo de urlBunnyMedia y un nombre legible de la carpeta de Bunny. El resto de campos pasa tal cual.
const CFG = __CFG__;
const ext = u => ((u || '').split('?')[0].split('.').pop() || '').toLowerCase();
return $input.all().map(it => {
  const j = it.json;
  const urls = String(j.urlBunnyMedia || '').split(',').map(s => s.trim()).filter(Boolean);
  const urlsVideo = urls.filter(u => CFG.video.extensiones.includes(ext(u)));
  const partes = (urls[0] || '').split('?')[0].split('/');
  const mondayItemName = j.mondayItemName || (partes.length > 2 ? decodeURIComponent(partes[partes.length - 2]) : '');
  return { json: { ...j, mondayItemName, urlsVideo } };
});
"""

JS_B_NO_OK = r"""
// Música NO OK o ERROR: una sola mutation en Monday. NO OK → «Estatus interno» = «%(etiqueta)s» + nota en el ítem.
// ERROR → solo la nota (el ítem se queda en su estado y se reintenta en el siguiente pase). Ni URL ni avance de estado.
const COL_ESTADO = '%(col)s', ETIQUETA_NO_OK = '%(etiqueta)s', HUB = '%(hub)s';
return $input.all().map(it => {
  const j = it.json;
  const itemId = String(j.mondayItemId || '').replace(/\D/g, '');
  const boardId = String(j.mondayBoardId || '').replace(/\D/g, '');
  if (!itemId || !boardId) throw new Error('Música: falta mondayItemId o mondayBoardId');
  const noOk = j.musica === 'NO OK';
  const c = j.cancion || {};
  const lineas = noOk
    ? ['🎵 Música NO OK (control de copyright)', j.detalle || '', c.isrc ? 'ISRC ' + c.isrc : '', '', 'Hay que cambiar la música de la pieza y volver a ponerla en el estado anterior.']
    : ['🎵 Música sin comprobar (control de copyright)', j.detalle || '', '', 'El ítem se queda como está; se vuelve a intentar en el siguiente pase. Si se repite, avisar a Josu.'];
  const cuerpo = lineas.filter((l, i, a) => l !== '' || (i > 0 && a[i - 1] !== '')).join('\n');
  const estado = noOk ? `e: change_simple_column_value(board_id: ${boardId}, item_id: ${itemId}, column_id: ${JSON.stringify(COL_ESTADO)}, value: ${JSON.stringify(ETIQUETA_NO_OK)}) { id } ` : '';
  const query = `mutation { ${estado}u: create_update(item_id: ${itemId}, body: ${JSON.stringify(cuerpo)}) { id } }`;
  const enlace = `https://smartbrand-sb.monday.com/boards/${boardId}/pulses/${itemId}`;
  const aviso = (noOk ? `🎵 **Música NO OK** · ${HUB} · «${j.mondayItemName || itemId}»` : `⚠️ **Música sin comprobar** · ${HUB} · «${j.mondayItemName || itemId}»`) + `\n${j.detalle || ''}\n${enlace}`;
  return { json: { ...j, noOk, graphqlQuery: { query }, aviso, enlaceMonday: enlace } };
});
""" % {"col": HUB["columnaEstado"], "etiqueta": HUB["etiquetaNoOk"], "hub": HUB["nombre"]}

JS_B_COMPROBAR = r"""
// Comprueba que Monday aceptó la escritura; si no, para el workflow (el error llega al workflow de errores).
const prev = $('Música · preparar NO OK').item.json;
const r = $json || {};
if (r.errors) throw new Error('Música: Monday rechazó la escritura del ítem ' + prev.mondayItemId + ': ' + JSON.stringify(r.errors));
if (!r.data || !r.data.u || !r.data.u.id) throw new Error('Música: Monday no confirmó la nota del ítem ' + prev.mondayItemId);
if (prev.noOk && !(r.data.e && r.data.e.id)) throw new Error('Música: Monday no confirmó el estado del ítem ' + prev.mondayItemId);
return { json: { ...prev, escrito: true } };
"""


# ---------------------------------------------------------------- helpers de nodos (mismo patrón que gen_validadores.py de Quadis)
def nid(): return str(uuid.uuid4())


class WF:
    def __init__(self, nombre):
        self.nombre, self.nodes, self.conns = nombre, [], {}

    def add(self, name, type_, params, pos, tv=2, **extra):
        n = {"parameters": params, "id": nid(), "name": name, "type": type_, "typeVersion": tv, "position": list(pos)}
        n.update(extra); self.nodes.append(n); return name

    def link(self, a, b, out=0, inp=0):
        self.conns.setdefault(a, {"main": []})
        while len(self.conns[a]["main"]) <= out: self.conns[a]["main"].append([])
        self.conns[a]["main"][out].append({"node": b, "type": "main", "index": inp})

    def cadena(self, *nombres):
        for a, b in zip(nombres, nombres[1:]): self.link(a, b)

    def guardar(self, archivo, completo=True):
        wf = {"name": self.nombre, "nodes": self.nodes, "connections": self.conns}
        if completo:
            wf.update({"settings": {"executionOrder": "v1", "callerPolicy": "workflowsFromSameOwner"}, "active": False})
        out = os.path.join(AQUI, archivo)
        json.dump(wf, open(out, "w"), ensure_ascii=False, indent=1)
        print(out, len(self.nodes), "nodos")


def code(wf, name, texto, pos, cada=False):
    p = {"jsCode": js(texto)}
    if cada: p["mode"] = "runOnceForEachItem"
    return wf.add(name, "n8n-nodes-base.code", p, pos)


def if_bool(wf, name, expr, pos):
    return wf.add(name, "n8n-nodes-base.if", {"conditions": {"options": {"version": 2, "caseSensitive": True, "typeValidation": "loose"}, "combinator": "and",
        "conditions": [{"id": nid(), "leftValue": expr, "rightValue": True, "operator": {"type": "boolean", "operation": "true", "singleValue": True}}]}, "options": {}}, pos, tv=2.2)


def http_acr(wf, name, params, pos):
    """Nodo HTTP contra ACRCloud: Bearer con la credencial «ACRCloud Console API»."""
    base = {"authentication": "genericCredentialType", "genericAuthType": "httpBearerAuth",
            "options": {"response": {"response": {"responseFormat": "json"}}, "timeout": 60000}}
    base.update(params)
    return wf.add(name, "n8n-nodes-base.httpRequest", base, pos, tv=4.2, onError="continueRegularOutput", alwaysOutputData=True)


def http_monday(wf, name, pos):
    return wf.add(name, "n8n-nodes-base.httpRequest", {"method": "POST", "url": "https://api.monday.com/v2", "authentication": "predefinedCredentialType",
        "nodeCredentialType": "mondayComApi", "sendHeaders": True, "headerParameters": {"parameters": [{"name": "API-Version", "value": "2024-10"}]},
        "sendBody": True, "specifyBody": "json", "jsonBody": "={{ $json.graphqlQuery }}", "options": {}}, pos, tv=4.2)


def leeme(wf, texto, pos, h=460, w=600, name="Léeme"):
    wf.add(name, "n8n-nodes-base.stickyNote", {"content": texto, "height": h, "width": w}, pos, tv=1)


# ================================================================ 1. WORKFLOW COMÚN
w = WF(CFG["nombreWorkflow"])
w.add("Lanzado desde el workflow de Bunny", "n8n-nodes-base.executeWorkflowTrigger", {"inputSource": "passthrough"}, (0, 200), tv=1.1)
w.add("Prueba manual", "n8n-nodes-base.manualTrigger", {}, (0, 420), tv=1)
code(w, "Entrada de prueba", JS_ENTRADA_PRUEBA, (220, 420))
code(w, "Preparar", JS_PREPARAR, (460, 200))
if_bool(w, "¿Hay vídeo?", "={{ $json.hayVideo }}", (680, 200))
http_acr(w, "ACRCloud · enviar URL", {"method": "POST", "url": "={{ $json._urlEnviar }}", "sendHeaders": True,
    "headerParameters": {"parameters": [{"name": "Accept", "value": "application/json"}]},
    "sendBody": True, "specifyBody": "json", "jsonBody": "={{ JSON.stringify($json._cuerpo) }}"}, (900, 100))
code(w, "Anotar envío", JS_ANOTAR_ENVIO, (1120, 100), cada=True)
if_bool(w, "¿Resuelto al enviar?", "={{ $json._listo }}", (1340, 100))
w.add("Esperar", "n8n-nodes-base.wait", {"amount": CFG["espera"]["segundos"]}, (1560, 200), tv=1.1, webhookId=nid())
http_acr(w, "ACRCloud · resultado", {"method": "GET", "url": "={{ $json._urlResultado }}", "sendHeaders": True,
    "headerParameters": {"parameters": [{"name": "Accept", "value": "application/json"}]}}, (1780, 200))
code(w, "Comprobar estado", JS_COMPROBAR_ESTADO, (2000, 200), cada=True)
if_bool(w, "¿Listo?", "={{ $json._listo }}", (2220, 200))
code(w, "Evaluar", JS_EVALUAR, (2460, 100), cada=True)
w.add("Unir", "n8n-nodes-base.merge", {}, (2700, 200), tv=3.2)
code(w, "Resultado", JS_RESULTADO, (2920, 200))
w.link("Lanzado desde el workflow de Bunny", "Preparar"); w.cadena("Prueba manual", "Entrada de prueba", "Preparar")
w.cadena("Preparar", "¿Hay vídeo?")
w.link("¿Hay vídeo?", "ACRCloud · enviar URL", 0); w.link("¿Hay vídeo?", "Unir", 1, 1)
w.cadena("ACRCloud · enviar URL", "Anotar envío", "¿Resuelto al enviar?")
w.link("¿Resuelto al enviar?", "Evaluar", 0); w.link("¿Resuelto al enviar?", "Esperar", 1)
w.cadena("Esperar", "ACRCloud · resultado", "Comprobar estado", "¿Listo?")
w.link("¿Listo?", "Evaluar", 0); w.link("¿Listo?", "Esperar", 1)
w.link("Evaluar", "Unir", 0, 0)
w.cadena("Unir", "Resultado")
leeme(w, f"## {CFG['nombreWorkflow']}\n\nWorkflow común para todos los hubs. Lo llama el paso de música de cada «Workflow Bunny» (validador o programar) con un item por ítem de Monday: "
      "`{ mondayBoardId, mondayItemId, mondayItemName, urlsVideo: [URL en Bunny…] }` más los campos que quiera conservar.\n\n"
      "Por cada vídeo: manda la URL a ACRCloud (File Scanning, `audio_url`), espera el resultado y decide. Devuelve **un item por entrada, en el mismo orden**, con los campos de entrada más "
      "`musica` (OK · NO OK · ERROR), `detalle`, `cancion` y `videos`.\n\n"
      f"- NO OK: canción reconocida con score ≥ {CFG['acrcloud']['umbralScore']} y ≥ {CFG['acrcloud']['duracionMinimaSeg']} s, o coincidencia de melodía ≥ {CFG['acrcloud']['duracionMinimaSeg']} s. "
      f"Sellos en lista blanca ({', '.join(CFG['acrcloud']['listaBlancaSellos'])}) → OK.\n- Sin vídeo, sin coincidencias o sin audio → OK.\n- No se pudo descargar o ACRCloud no termina en "
      f"{CFG['espera']['segundos'] * CFG['espera']['maxIntentos']} s → ERROR.\n\n**Credenciales al importar**\n- Nodos «ACRCloud ·» → Bearer Auth **«ACRCloud Console API»** (token de la consola de ACRCloud).\n\n"
      "**Antes de activar**: rellenar `acrcloud.containerId` en `musica/config.json` y regenerar con `python3 musica/gen_musica.py` (o editarlo en los nodos Code). "
      "No escribe en Monday ni en Discord: eso lo hace el paso de música del workflow que llama.", (0, -560), h=620)
w.guardar("sb_Musica_validacion.json")

# ================================================================ 2. PASO DE MÚSICA PARA EL WORKFLOW DE BUNNY DEL HUB
p = WF("Paso de música · " + HUB["nombre"])
code(p, "Música · preparar", JS_B_PREPARAR, (0, 0))
p.add("Música · comprobar", "n8n-nodes-base.executeWorkflow", {"workflowId": {"__rl": True, "mode": "list", "value": "", "cachedResultName": CFG["nombreWorkflow"]},
      "options": {"waitForSubWorkflow": True}}, (220, 0), tv=1.2)
if_bool(p, "¿Música OK?", "={{ $json.musica === 'OK' }}", (440, 0))
code(p, "Música · preparar NO OK", JS_B_NO_OK, (660, 200))
http_monday(p, "Música · escribir en Monday", (880, 200))
code(p, "Música · comprobar escritura", JS_B_COMPROBAR, (1100, 200), cada=True)
p.add("Música · avisar en Discord", "n8n-nodes-base.discord", {"authentication": "webhook", "content": "={{ $json.aviso }}", "options": {}}, (1320, 200), tv=2, onError="continueRegularOutput")
p.cadena("Música · preparar", "Música · comprobar", "¿Música OK?")
p.link("¿Música OK?", "Música · preparar NO OK", 1)
p.cadena("Música · preparar NO OK", "Música · escribir en Monday", "Música · comprobar escritura", "Música · avisar en Discord")
leeme(p, f"## Paso de música · {HUB['nombre']} ({HUB['workflowBunny']})\n\nPegar estos nodos en el workflow de Bunny y hacer **dos conexiones a mano**:\n"
      "1. «Clasificar y agrupar URLs» → «Música · preparar» (quitar la conexión directa que va a «Preparar cambios para Monday»).\n"
      "2. «¿Música OK?» salida **true** → «Preparar cambios para Monday».\n\n"
      f"Con música OK todo sigue como hoy. Con NO OK no se escriben las URL ni avanza el estado: «{HUB['columnaEstado']}» pasa a **«{HUB['etiquetaNoOk']}»** (la etiqueta tiene que existir), "
      "nota en el ítem y aviso en Discord. Con ERROR (no se pudo comprobar) solo nota y aviso; el ítem se queda como está y se reintenta en el siguiente pase.\n\n"
      "**Al pegar**\n- «Música · comprobar» → elegir el workflow «" + CFG["nombreWorkflow"] + "».\n- «Música · escribir en Monday» → credencial monday.com API.\n"
      f"- «Música · avisar en Discord» → credencial Discord Webhook **«Discord {CFG['aviso']['canal']}»**.", (0, -420), h=440, w=640)
p.guardar("paso_musica_bunny.json", completo=False)
