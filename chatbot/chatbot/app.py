"""Chat para el tótem. Correr: python app.py  y abrir http://localhost:8000"""
import json, re
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import numpy as np
from modelo import embeber, rasgos

UMBRAL = 0.45   # ajustar con evaluar.py
NO_SE = "No tengo esa información. Consultá en la oficina de Alumnado."

base = np.load("base.npz")
docs = json.loads(Path("base.json").read_text(encoding="utf-8"))

def buscar(pregunta):
    if not rasgos(pregunta):
        return 0.0, None
    sims = base["V"] @ embeber([pregunta], base["E"], base["idf"])[0]  # coseno
    i = int(sims.argmax())
    return float(sims[i]), docs[int(base["apunta"][i])]

def responder(pregunta):
    # Los paros cambian día a día: no se aprenden, se leen de avisos.json
    if re.search(r"\b(paros?|huelgas?)\b", pregunta.lower()):
        hoy = date.today().isoformat()
        avisos = json.loads(Path("avisos.json").read_text(encoding="utf-8"))
        vigentes = [a["texto"] for a in avisos if a["desde"] <= hoy <= a["hasta"]]
        return " ".join(vigentes) or "No tengo avisos de paro cargados. Confirmalo en los canales oficiales."
    puntaje, doc = buscar(pregunta)
    if puntaje < UMBRAL:
        return NO_SE
    return f'{doc["respuesta"]}\n\nFuente: {doc["fuente"]}'

PAGINA = """<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Consultas</title>
<style>
body{margin:0;height:100vh;display:flex;flex-direction:column;background:#eef2f4;color:#14303a;font:22px system-ui,sans-serif}
header{background:#0f4c5c;color:#fff;padding:20px 28px;font-size:30px}
main{flex:1;overflow:auto;padding:24px;display:flex;flex-direction:column;gap:14px}
p{margin:0;padding:14px 20px;border-radius:14px;background:#fff;max-width:75%;white-space:pre-wrap}
p.yo{align-self:flex-end;background:#cfe6ec}
footer{display:flex;gap:12px;padding:18px}
input{flex:1;font:inherit;padding:16px;border:2px solid #0f4c5c;border-radius:10px}
button{font:inherit;padding:0 30px;border:0;border-radius:10px;background:#0f4c5c;color:#fff}
</style>
<header>Consultas de alumnos y docentes</header><main></main>
<footer><input placeholder="Escribí tu pregunta" maxlength="300" autocomplete="off"><button>Preguntar</button></footer>
<script>
const m=document.querySelector("main"),i=document.querySelector("input"),b=document.querySelector("button");let t;
function msg(x,c){const p=document.createElement("p");p.textContent=x;p.className=c||"";m.append(p);m.scrollTop=m.scrollHeight}
function inicio(){m.replaceChildren();i.value="";msg("Hola. ¿Qué querés consultar?")}
function reloj(){clearTimeout(t);t=setTimeout(inicio,60000)}
async function enviar(){const q=i.value.trim();if(!q)return;msg(q,"yo");i.value="";reloj();
try{const r=await fetch("/preguntar",{method:"POST",body:q});if(!r.ok)throw 0;msg(await r.text())}
catch(e){msg("No pude responder. Probá de nuevo.")}}
b.onclick=enviar;i.oninput=reloj;i.onkeydown=e=>{if(e.key==="Enter")enviar()};inicio();
</script></html>"""

class Servidor(BaseHTTPRequestHandler):
    def enviar(self, texto, tipo):
        self.send_response(200)
        self.send_header("Content-Type", tipo + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(texto.encode())
    def do_GET(self):
        self.enviar(PAGINA, "text/html")
    def do_POST(self):
        n = min(int(self.headers.get("Content-Length", 0)), 2000)
        self.enviar(responder(self.rfile.read(n).decode("utf-8", "ignore")), "text/plain")

if __name__ == "__main__":
    print("Abrí http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Servidor).serve_forever()
