#!/usr/bin/env python3
"""Primera comprobación real con ACRCloud (tarea «seis audios de prueba y umbrales»), sin n8n.
Manda vídeos o audios a File Scanning, espera el resultado y aplica el MISMO criterio que el workflow
(musica/config.json: umbral de score, duración mínima, lista blanca) para ver qué saldría: OK, NO OK o ERROR.

Token: variable de entorno ACRCLOUD_TOKEN (token de la consola de ACRCloud). Nunca en el repo ni en el chat.
Contenedor: musica/config.json → acrcloud.containerId, o --contenedor. Con --crear-contenedor se crea uno nuevo
(huella + melodía, región eu-west-1) y se imprime su id para copiarlo en config.json.

Uso:
  python3 scripts/prueba_acrcloud.py --crear-contenedor
  python3 scripts/prueba_acrcloud.py --url https://…/pieza1.mp4 --url https://…/pieza2.mp4
  python3 scripts/prueba_acrcloud.py --archivo /ruta/pista.mp3 --archivo /ruta/reel.mp4
  python3 scripts/prueba_acrcloud.py --simular          (sin red: comprueba el criterio con respuestas inventadas)
Salida: una línea por archivo con la decisión, la canción detectada, el score y los segundos; al final, un resumen.
"""
import argparse, json, mimetypes, os, sys, time, urllib.request, urllib.error, uuid

AQUI = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(AQUI, "..", "musica", "config.json")))
ACR = CFG["acrcloud"]
HOST_CONSOLA = "https://api-v2.acrcloud.com"   # crear contenedores
TOKEN = os.environ.get("ACRCLOUD_TOKEN", "")


# ---------------------------------------------------------------- criterio (copia en Python del nodo «Evaluar» del workflow)
def evaluar(estado, resultados, detalle_error=""):
    """Devuelve (decision, detalle, cancion). Mantener igual que JS_EVALUAR en musica/gen_musica.py."""
    def nombres(xs): return ", ".join(a.get("name", "") for a in (xs or []) if a and a.get("name"))
    def describir(r): return f"«{r.get('title') or '?'}» de {nombres(r.get('artists')) or '?'}" + (f" ({r['label']})" if r.get("label") else "")
    def lista_blanca(r): return any(s.lower() in (r.get("label") or "").lower() for s in ACR["listaBlancaSellos"])
    if estado == -1: return "OK", "ACRCloud no reconoce ninguna canción", None
    if estado == -2: return "OK", "El vídeo no tiene audio que analizar", None
    if estado == -3: return "ERROR", "ACRCloud no pudo descargar el archivo", None
    if estado != 1: return "ERROR", detalle_error or f"ACRCloud devolvió el estado {estado}", None
    R = resultados or {}
    minimo = ACR["duracionMinimaSeg"]
    huellas = [dict(m, tipo="huella") for m in R.get("music") or [] if m.get("result") and (m["result"].get("score") or 0) >= ACR["umbralScore"] and (m.get("played_duration") or 0) >= minimo]
    melodias = [dict(m, tipo="melodía") for m in R.get("cover_songs") or [] if m.get("result") and (m.get("played_duration") or 0) >= minimo]
    todas = huellas + melodias
    if not todas:
        n = len(R.get("music") or []) + len(R.get("cover_songs") or [])
        return "OK", f"Sin coincidencias relevantes (hay {n} por debajo del umbral)", None
    malas = [m for m in todas if not lista_blanca(m["result"])]
    if not malas: return "OK", "Sello en lista blanca: " + describir(todas[0]["result"]), None
    peor = max(malas, key=lambda m: m.get("played_duration") or 0)
    r = peor["result"]
    cancion = {"titulo": r.get("title", ""), "artista": nombres(r.get("artists")), "sello": r.get("label", ""), "score": r.get("score"),
               "segundos": round(peor.get("played_duration") or 0), "tipo": peor["tipo"], "isrc": (r.get("external_ids") or {}).get("isrc", "")}
    det = f"Suena {describir(r)} durante {cancion['segundos']} s ({peor['tipo']}" + (f", score {r['score']}" if r.get("score") else "") + ")"
    return "NO OK", det, cancion


# ---------------------------------------------------------------- llamadas a ACRCloud
def llamar(metodo, url, cuerpo=None, binario=None):
    if not TOKEN: sys.exit("Falta ACRCLOUD_TOKEN en el entorno (token de la consola de ACRCloud).")
    cab = {"Authorization": "Bearer " + TOKEN, "Accept": "application/json"}
    datos = None
    if binario is not None:
        limite = uuid.uuid4().hex
        cab["Content-Type"] = "multipart/form-data; boundary=" + limite
        partes = []
        for k, v in cuerpo.items():
            partes.append(f"--{limite}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
        nombre, contenido, tipo = binario
        partes.append(f"--{limite}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{nombre}\"\r\nContent-Type: {tipo}\r\n\r\n".encode() + contenido + b"\r\n")
        partes.append(f"--{limite}--\r\n".encode())
        datos = b"".join(partes)
    elif cuerpo is not None:
        cab["Content-Type"] = "application/json"
        datos = json.dumps(cuerpo).encode()
    req = urllib.request.Request(url, data=datos, method=metodo, headers=cab)
    try:
        with urllib.request.urlopen(req, timeout=120) as r: return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read().decode() or "{}")
        except Exception: return e.code, {}


def crear_contenedor():
    cuerpo = {"name": "sb · Música · validación", "audio_type": "music", "engine": 3, "region": "eu-west-1",
              "policy": {"type": "traverse", "interval": 0, "rec_length": 10}}
    st, r = llamar("POST", HOST_CONSOLA + "/api/fs-containers", cuerpo)
    if st != 200 and st != 201: sys.exit(f"No se pudo crear el contenedor (HTTP {st}): {json.dumps(r)[:400]}")
    cid = (r.get("data") or {}).get("id")
    print(f"Contenedor creado: id {cid}. Copiarlo en musica/config.json → acrcloud.containerId y regenerar.")
    return cid


def enviar(cid, url=None, archivo=None):
    base = ACR["host"].rstrip("/") + f"/api/fs-containers/{cid}/files"
    if url:
        st, r = llamar("POST", base, {"data_type": "audio_url", "url": url, "name": url.split("?")[0].split("/")[-1]})
    else:
        nombre = os.path.basename(archivo)
        tipo = mimetypes.guess_type(nombre)[0] or "application/octet-stream"
        st, r = llamar("POST", base, {"data_type": "audio", "name": nombre}, (nombre, open(archivo, "rb").read(), tipo))
    fid = (r.get("data") or {}).get("id")
    if not fid: return None, f"ACRCloud no aceptó el envío (HTTP {st}): {json.dumps(r)[:300]}"
    return fid, ""


def esperar(cid, fid):
    url = ACR["host"].rstrip("/") + f"/api/fs-containers/{cid}/files/{fid}"
    for intento in range(1, CFG["espera"]["maxIntentos"] + 1):
        time.sleep(CFG["espera"]["segundos"])
        st, r = llamar("GET", url)
        d = (r.get("data") or [{}])
        d = d[0] if isinstance(d, list) else d
        estado = d.get("state")
        print(f"    intento {intento}: estado {estado}", file=sys.stderr)
        if estado not in (0, None): return estado, d.get("results"), d.get("duration"), ""
    return -8, None, None, f"ACRCloud no terminó en {CFG['espera']['maxIntentos'] * CFG['espera']['segundos']} s"


# ---------------------------------------------------------------- simulación (sin red)
SIMULADOS = [
    ("magnific_ia.mp4", -1, None),
    ("epidemic_sunny_days.mp4", 1, {"music": [{"played_duration": 30, "result": {"title": "Sunny Days", "artists": [{"name": "Ooyy"}], "label": "Epidemic Sound", "score": 95}}]}),
    ("comercial_the_weeknd.mp4", 1, {"music": [{"played_duration": 28, "result": {"title": "Blinding Lights", "artists": [{"name": "The Weeknd"}], "label": "Republic", "score": 100, "external_ids": {"isrc": "USUG11903267"}}}]}),
    ("cover_ed_sheeran.mp4", 1, {"cover_songs": [{"played_duration": 20, "result": {"title": "Shape of You", "artists": [{"name": "Ed Sheeran"}], "label": "Asylum"}}]}),
    ("blip_corto.mp4", 1, {"music": [{"played_duration": 2, "result": {"title": "Ruido", "artists": [{"name": "X"}], "label": "Y", "score": 72}}]}),
    ("sin_audio.mp4", -2, None),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--crear-contenedor", action="store_true")
    ap.add_argument("--contenedor", default=ACR.get("containerId", ""))
    ap.add_argument("--url", action="append", default=[], help="URL pública del vídeo o audio (Bunny)")
    ap.add_argument("--archivo", action="append", default=[], help="archivo local (se sube a ACRCloud)")
    ap.add_argument("--simular", action="store_true", help="sin red: respuestas inventadas para probar el criterio")
    a = ap.parse_args()

    filas = []
    if a.simular:
        for nombre, estado, res in SIMULADOS: filas.append((nombre,) + evaluar(estado, res))
    else:
        cid = crear_contenedor() if a.crear_contenedor else a.contenedor
        if not cid: sys.exit("Falta el id del contenedor: --contenedor, musica/config.json o --crear-contenedor.")
        if not a.url and not a.archivo: return
        for u in a.url + a.archivo:
            es_url = u in a.url
            print(f"→ {u}", file=sys.stderr)
            fid, err = enviar(cid, url=u if es_url else None, archivo=None if es_url else u)
            if not fid: filas.append((u, "ERROR", err, None)); continue
            estado, res, dur, err = esperar(cid, fid)
            filas.append((u,) + evaluar(estado, res, err))

    print(f"\n{'Archivo':40} {'Decisión':8} Detalle")
    for nombre, dec, det, c in filas:
        print(f"{os.path.basename(nombre.split('?')[0])[:40]:40} {dec:8} {det}")
    n = {d: sum(1 for f in filas if f[1] == d) for d in ("OK", "NO OK", "ERROR")}
    print(f"\n{len(filas)} archivos · OK {n['OK']} · NO OK {n['NO OK']} · ERROR {n['ERROR']} · umbral score {ACR['umbralScore']}, mínimo {ACR['duracionMinimaSeg']} s, lista blanca {ACR['listaBlancaSellos']}")


if __name__ == "__main__":
    main()
