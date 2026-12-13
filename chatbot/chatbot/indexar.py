"""Lee los PDF, entrena el modelo y crea la base vectorial. Correr: python indexar.py
import json, random, re
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from modelo import calcular_idf, entrenar, embeber

def fragmentar(texto, minimo=60):
    actual, nuevas = [], 0
    for o in re.split(r"(?<=[.!?])\s+", " ".join(texto.split())):
        actual.append(o); nuevas += 1
        if len(" ".join(actual).split()) >= minimo:
            yield " ".join(actual)
            actual, nuevas = actual[-1:], 0   # solapa una oración
    if nuevas and " ".join(actual).strip():
        yield " ".join(actual)

docs = []   # cada uno: texto de respuesta y fuente
preguntas, destino = [], []
for item in json.loads(Path("preguntas.json").read_text(encoding="utf-8")):
    for p in item["preguntas"]:
        preguntas.append(p); destino.append(len(docs))
    docs.append({"respuesta": item["respuesta"], "fuente": item["fuente"]})
n_faq, n_ejemplos = len(docs), len(preguntas)

for pdf in Path("docs").glob("*.pdf"):
    for num, pagina in enumerate(PdfReader(pdf).pages, 1):
        for frag in fragmentar(pagina.extract_text() or ""):
            docs.append({"respuesta": frag, "fuente": f"{pdf.name}, pág. {num}"})
print(f"{n_faq} respuestas curadas, {len(docs)-n_faq} fragmentos de PDF")

# Más datos de entrenamiento: "preguntas" artificiales con palabras sueltas de cada texto
random.seed(0)
for i, d in enumerate(docs):
    palabras = d["respuesta"].split()
    for _ in range(5):
        preguntas.append(" ".join(random.sample(palabras, min(7, len(palabras))))); destino.append(i)

textos = [d["respuesta"] for d in docs]
idf = calcular_idf(textos + preguntas[:n_ejemplos])
E = entrenar(preguntas, destino, textos, idf)

# BASE VECTORIAL: un vector por cada texto buscable + a qué respuesta apunta
claves = preguntas[:n_ejemplos] + textos
apunta = destino[:n_ejemplos] + list(range(len(docs)))
np.savez("base.npz", E=E, V=embeber(claves, E, idf), idf=idf, apunta=apunta)
Path("base.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
print("Base creada.")
"""
"""Lee los PDF y Word, entrena el modelo y crea la base vectorial. Correr: python indexar.py"""
import json, random, re
from pathlib import Path
import numpy as np
from pypdf import PdfReader
from docx import Document  # <--- 1. Nueva importación
from modelo import calcular_idf, entrenar, embeber

def fragmentar(texto, minimo=60):
    actual, nuevas = [], 0
    for o in re.split(r"(?<=[.!?])\s+", " ".join(texto.split())):
        actual.append(o); nuevas += 1
        if len(" ".join(actual).split()) >= minimo:
            yield " ".join(actual)
            actual, nuevas = actual[-1:], 0   # solapa una oración
    if nuevas and " ".join(actual).strip():
        yield " ".join(actual)

docs = []   # cada uno: texto de respuesta y fuente
preguntas, destino = [], []
for item in json.loads(Path("preguntas.json").read_text(encoding="utf-8")):
    for p in item["preguntas"]:
        preguntas.append(p); destino.append(len(docs))
    docs.append({"respuesta": item["respuesta"], "fuente": item["fuente"]})
n_faq, n_ejemplos = len(docs), len(preguntas)

# Lectura de PDF
for pdf in Path("docs").glob("*.pdf"):
    for num, pagina in enumerate(PdfReader(pdf).pages, 1):
        for frag in fragmentar(pagina.extract_text() or ""):
            docs.append({"respuesta": frag, "fuente": f"{pdf.name}, pág. {num}"})
n_pdf = len(docs) - n_faq

# <--- 2. Nuevo bloque para lectura de Word (.docx)
for docx_path in Path("docs").glob("*.docx"):
    # Ignora archivos temporales ocultos que crea Word cuando está abierto (empiezan con ~$)
    if docx_path.name.startswith("~$"):
        continue
    doc = Document(docx_path)
    texto_word = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    for frag in fragmentar(texto_word):
        docs.append({"respuesta": frag, "fuente": docx_path.name})
n_word = len(docs) - n_faq - n_pdf

print(f"{n_faq} respuestas curadas, {n_pdf} fragmentos de PDF, {n_word} fragmentos de Word")

# Más datos de entrenamiento: "preguntas" artificiales con palabras sueltas de cada texto
random.seed(0)
for i, d in enumerate(docs):
    palabras = d["respuesta"].split()
    for _ in range(5):
        preguntas.append(" ".join(random.sample(palabras, min(7, len(palabras))))); destino.append(i)

textos = [d["respuesta"] for d in docs]
idf = calcular_idf(textos + preguntas[:n_ejemplos])
E = entrenar(preguntas, destino, textos, idf)

# BASE VECTORIAL: un vector por cada texto buscable + a qué respuesta apunta
claves = preguntas[:n_ejemplos] + textos
apunta = destino[:n_ejemplos] + list(range(len(docs)))
np.savez("base.npz", E=E, V=embeber(claves, E, idf), idf=idf, apunta=apunta)
Path("base.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
print("Base creada.")