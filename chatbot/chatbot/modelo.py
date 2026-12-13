"""Nuestro modelo de embeddings, hecho desde cero (sin modelos preentrenados)."""
import re, unicodedata, zlib
import numpy as np
from scipy.sparse import csr_matrix

CUBOS = 20000   # cantidad de "casilleros" para palabras y pedazos de palabras
DIM = 128       # tamaño de cada embedding
VACIAS = set("a al de del el la los las un una y o en con por para que se me mi lo le es son".split())

def rasgos(texto):
    """Texto -> {id: peso}. Usa palabras y trigramas (tolera errores de tipeo)."""
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")  # quita tildes
    r = {}
    for p in re.findall(r"[a-z0-9]+", t):
        if p in VACIAS:
            continue
        m = f"<{p}>"
        tri = [m[i:i+3] for i in range(len(m) - 2)]
        for nombre, peso in [("w:" + p, 1.0)] + [(g, 1.0 / len(tri)) for g in tri]:
            i = zlib.crc32(nombre.encode()) % CUBOS
            r[i] = r.get(i, 0) + peso
    return r

def calcular_idf(textos):
    """Las palabras raras pesan más que las que aparecen en todos lados."""
    df = np.zeros(CUBOS)
    for t in textos:
        df[list(rasgos(t))] += 1
    return np.log((len(textos) + 1) / (df + 1)) + 1

def matriz(textos, idf):
    """Una fila por texto, una columna por casillero."""
    filas, cols, vals = [], [], []
    for n, t in enumerate(textos):
        r = rasgos(t)
        total = sum(p * idf[i] for i, p in r.items())
        for i, p in r.items():
            filas.append(n); cols.append(i); vals.append(p * idf[i] / total)
    return csr_matrix((vals, (filas, cols)), shape=(len(textos), CUBOS))

def normalizar(V):
    n = np.linalg.norm(V, axis=1, keepdims=True) + 1e-9
    return V / n, n

def embeber(textos, E, idf):
    return normalizar(matriz(textos, idf) @ E)[0]

def entrenar(preguntas, destino, documentos, idf, epocas=30, T=0.1, lr=0.02):
    """Aprende E para que cada pregunta quede cerca de SU documento y lejos del resto."""
    rng = np.random.default_rng(0)
    E = rng.normal(0, 1 / np.sqrt(DIM), (CUBOS, DIM))
    G = np.zeros_like(E)
    Aq, Ad = matriz(preguntas, idf), matriz(documentos, idf)
    destino = np.array(destino)
    for ep in range(epocas):
        orden, perdida = rng.permutation(len(preguntas)), 0
        for ini in range(0, len(orden), 32):
            b = orden[ini:ini+32]
            # 1) hacia adelante
            Q, nq = normalizar(Aq[b] @ E)
            D, nd = normalizar(Ad @ E)
            z = Q @ D.T / T
            p = np.exp(z - z.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)          # softmax
            fila = np.arange(len(b))
            perdida -= np.log(p[fila, destino[b]] + 1e-12).sum()
            # 2) hacia atrás (derivadas a mano)
            p[fila, destino[b]] -= 1
            p /= len(b)
            dQ, dD = p @ D / T, p.T @ Q / T
            dQ = (dQ - (dQ * Q).sum(1, keepdims=True) * Q) / nq
            dD = (dD - (dD * D).sum(1, keepdims=True) * D) / nd
            grad = Aq[b].T @ dQ + Ad.T @ dD
            # 3) actualizar pesos (Adagrad)
            G += grad ** 2
            E -= lr * grad / (np.sqrt(G) + 1e-8)
        print(f"época {ep+1}: pérdida {perdida/len(preguntas):.3f}")
    return E

    """opcion de codigo sin expresiones regulares"""
"""Nuestro modelo de embeddings, hecho desde cero (sin modelos preentrenados)."""
"""
import unicodedata
import zlib
import numpy as np
from scipy.sparse import csr_matrix

CUBOS = 20000
DIM = 128

VACIAS = set(
    "a al de del el la los las un una y o en con por para que se me mi lo le es son".split()
)


def separar_palabras(texto):
    Separa el texto en palabras sin utilizar expresiones regulares.

    palabras = []
    palabra_actual = ""

    for caracter in texto:

        if caracter.isalnum() and caracter.isascii():
            palabra_actual += caracter

        else:
            if palabra_actual != "":
                palabras.append(palabra_actual)
                palabra_actual = ""

    if palabra_actual != "":
        palabras.append(palabra_actual)

    return palabras


def rasgos(texto):
    Texto -> {id: peso}. Usa palabras y trigramas.

    t = unicodedata.normalize("NFD", texto.lower())

    t = "".join(
        c for c in t
        if unicodedata.category(c) != "Mn"
    )

    r = {}

    palabras = separar_palabras(t)

    for p in palabras:

        if p in VACIAS:
            continue

        m = f"<{p}>"

        tri = []

        for i in range(len(m) - 2):
            tri.append(m[i:i+3])

        elementos = [("w:" + p, 1.0)]

        for g in tri:
            elementos.append((g, 1.0 / len(tri)))

        for nombre, peso in elementos:

            i = zlib.crc32(nombre.encode()) % CUBOS

            r[i] = r.get(i, 0) + peso

    return r


def calcular_idf(textos):
    Las palabras raras pesan más que las que aparecen en todos lados.

    df = np.zeros(CUBOS)

    for t in textos:
        df[list(rasgos(t))] += 1

    return np.log((len(textos) + 1) / (df + 1)) + 1


def matriz(textos, idf):
    Una fila por texto, una columna por casillero.

    filas, cols, vals = [], [], []

    for n, t in enumerate(textos):

        r = rasgos(t)

        total = sum(p * idf[i] for i, p in r.items())

        for i, p in r.items():

            filas.append(n)
            cols.append(i)
            vals.append(p * idf[i] / total)

    return csr_matrix(
        (vals, (filas, cols)),
        shape=(len(textos), CUBOS)
    )


def normalizar(V):

    n = np.linalg.norm(V, axis=1, keepdims=True) + 1e-9

    return V / n, n


def embeber(textos, E, idf):

    return normalizar(matriz(textos, idf) @ E)[0]


def entrenar(preguntas, destino, documentos, idf,
             epocas=30, T=0.1, lr=0.02):

    Aprende E para que cada pregunta quede cerca de SU documento y lejos del resto.

    rng = np.random.default_rng(0)

    E = rng.normal(0, 1 / np.sqrt(DIM), (CUBOS, DIM))

    G = np.zeros_like(E)

    Aq, Ad = matriz(preguntas, idf), matriz(documentos, idf)

    destino = np.array(destino)

    for ep in range(epocas):

        orden = rng.permutation(len(preguntas))
        perdida = 0

        for ini in range(0, len(orden), 32):

            b = orden[ini:ini+32]

            # 1) hacia adelante

            Q, nq = normalizar(Aq[b] @ E)
            D, nd = normalizar(Ad @ E)

            z = Q @ D.T / T

            p = np.exp(z - z.max(1, keepdims=True))

            p /= p.sum(1, keepdims=True)

            fila = np.arange(len(b))

            perdida -= np.log(p[fila, destino[b]] + 1e-12).sum()

            # 2) hacia atrás (derivadas a mano)

            p[fila, destino[b]] -= 1

            p /= len(b)

            dQ, dD = p @ D / T, p.T @ Q / T

            dQ = (dQ - (dQ * Q).sum(1, keepdims=True) * Q) / nq

            dD = (dD - (dD * D).sum(1, keepdims=True) * D) / nd

            grad = Aq[b].T @ dQ + Ad.T @ dD

            # 3) actualizar pesos (Adagrad)

            G += grad ** 2

            E -= lr * grad / (np.sqrt(G) + 1e-8)

        print(f"época {ep+1}: pérdida {perdida/len(preguntas):.3f}")

    return E

    """
