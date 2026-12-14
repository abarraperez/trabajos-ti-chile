"""Filtro de cargos TI / telecomunicaciones / soporte / software.

Se aplica sobre el título (y el área si el sitio la entrega), no sobre la
descripción completa, para evitar falsos positivos tipo "manejo de sistemas"
en avisos de ventas.

Los términos se escriben tal como se leen. Al comparar se ignoran
mayúsculas y tildes, y cada palabra acepta género y plural:
"ingeniero informático" también calza con "Ingeniera Informática" o
"ingenieros informáticos".
"""
import re
import unicodedata

TERMINOS = {
    "informática": [
        "informática", "ingeniero informático",
        "ingeniero en informática", "técnico en informática",
        "analista informático", "microinformática",
    ],
    "computación": [
        "computación", "computacional", "ingeniero en computación",
        "técnico en computación",
    ],
    "TI": ["TI", "IT", "TIC", "tecnologías de la información"],
    "soporte": [
        "soporte técnico", "soporte TI", "soporte IT", "soporte informático",
        "soporte computacional", "soporte de sistemas", "soporte a usuarios",
        "soporte usuario", "soporte N1", "soporte N2", "soporte nivel",
        "técnico de soporte",
    ],
    "mesa de ayuda": ["mesa de ayuda", "mesa de servicio", "help desk", "helpdesk", "service desk"],
    "software": ["software", "ingeniero de software", "desarrollo de software"],
    "programación": [
        "programador", "analista programador", "desarrollador", "developer",
        "full stack", "fullstack", "frontend", "front end", "backend", "back end",
    ],
    "sistemas": [
        "ingeniero en sistemas", "ingeniero de sistemas", "analista de sistemas",
        "jefe de sistemas", "encargado de sistemas", "administrador de sistemas",
        "técnico en sistemas", "sistemas informáticos",
    ],
    "telecomunicaciones": [
        "telecomunicaciones", "telecom", "ingeniero en telecomunicaciones",
        "técnico en telecomunicaciones",
    ],
    "redes": [
        "redes", "networking", "NOC", "fibra óptica", "FTTH", "Cisco",
        "cableado estructurado",
    ],
    "ciberseguridad": [
        "ciberseguridad", "seguridad informática", "seguridad de la información", "SOC",
    ],
    "infraestructura": [
        "infraestructura TI", "infraestructura tecnológica", "sysadmin", "devops",
        "cloud", "data center", "datacenter", "administrador de servidores",
    ],
    "datos": [
        "analista de datos", "ingeniero de datos", "base de datos", "DBA",
        "data engineer", "data analyst", "data scientist", "BI",
        "business intelligence",
    ],
    "tecnología": [
        "tecnológico", "inteligencia artificial", "transformación digital",
        "jefe de tecnología", "gerente de tecnología", "jefe TI", "gerente TI",
    ],
    "web y QA": ["web", "QA", "tester"],
}

# "redes" no cuenta si son de agua, eléctricas, etc.
_NO_REDES = r"(?!\s+(de\s+)?(agua|humedas|secas|sanitari\w*|electric\w*|alcantarillado|gas|incendio|sociales|contra))"

# Cargos comerciales que mencionan el rubro pero no son de TI/telecom
# (p. ej. "Ejecutivo de Ventas Telecomunicaciones").
EXCLUIR = re.compile(
    r"\bventas?\b|vendedor\w*|ejecutiv\w*\s+(comercial|de\s+(ventas|negocios|nuevos\s+negocios|atencion))"
    r"|\bcomercial\b|call\s*center|televent\w*"
)


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto or "")
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", texto.lower())


def _palabra(p: str) -> str:
    """Una palabra con su variante de género/plural."""
    if p == "jefe":
        return "jef[ea]s?"
    if len(p) <= 4 or not p.isalpha():  # siglas: TI, NOC, BI, QA, N1…
        return re.escape(p) + "s?"
    if p[-1] in "oa":
        return re.escape(p[:-1]) + "[oa]s?"
    if p[-1] == "e":
        return re.escape(p) + "s?"
    return re.escape(p) + "(a|as|es|s)?"


def _regex(termino: str) -> re.Pattern:
    partes = [_palabra(p) for p in normalizar(termino).split()]
    rx = r"\b" + r"\s+".join(partes) + r"\b"
    if normalizar(termino) == "redes":
        rx += _NO_REDES
    return re.compile(rx)


_COMPILADOS = [(t, _regex(t)) for lista in TERMINOS.values() for t in lista]


def coincidencias(*textos: str) -> list[str]:
    """Términos de TERMINOS que aparecen en el texto (vacío = no es TI)."""
    t = normalizar(" ".join(x for x in textos if x))
    if EXCLUIR.search(t):
        return []
    hallados = [(termino, m.span()) for termino, rx in _COMPILADOS if (m := rx.search(t))]
    # se deja el término más específico: se descarta el que queda dentro de otro
    return [
        termino for termino, (a, b) in hallados
        if not any(x <= a and b <= y and (x, y) != (a, b) for _, (x, y) in hallados)
    ]


# Palabras que se usan para buscar en sitios que aceptan búsqueda por texto
# (Computrabajo y Chiletrabajos). Los demás sitios recorren todo el listado
# de la región y aplican TERMINOS sobre cada título.
PALABRAS_BUSQUEDA = [
    "informatica",
    "ingeniero informatico",
    "soporte",
    "mesa de ayuda",
    "telecomunicaciones",
    "fibra optica",
    "software",
    "sistemas",
    "redes",
    "programador",
    "analista programador",
    "desarrollador",
    "computacion",
    "tecnologia",
]

# Comunas de la Región de Tarapacá (para filtrar listados nacionales).
COMUNAS_TARAPACA = [
    "tarapaca", "iquique", "alto hospicio", "pozo almonte", "pica",
    "huara", "camina", "colchane",
]


def es_tarapaca(texto: str) -> bool:
    t = normalizar(texto)
    return any(c in t for c in COMUNAS_TARAPACA) or re.search(r"region i\b", t) is not None
