"""Filtro de cargos TI / telecomunicaciones / soporte / software.

Se aplica sobre el título (y el área/categoría si el sitio la entrega),
no sobre la descripción completa, para evitar falsos positivos tipo
"manejo de sistemas" en avisos de ventas.
"""
import re
import unicodedata

# Términos que por sí solos indican un cargo del rubro.
PATRONES = {
    "informática": r"informatic\w*",
    "computación": r"computaci\w*|computacional\w*",
    "TI": r"\bti\b|\bit\b|\btic\b|\btics\b",
    "soporte técnico": r"soporte\s+(tecnico|ti|it|informatico|computacional|de\s+sistemas|a\s+usuarios?|usuarios?|n[12]|nivel)",
    "mesa de ayuda": r"mesa\s+de\s+(ayuda|servicio)|help\s*desk|service\s*desk",
    "software": r"software",
    "desarrollo": r"desarrollador\w*|programador\w*|developer|full\s*stack|front\s*end|back\s*end|frontend|backend",
    "sistemas": r"(ingenier[oa]|analista|jefe|encargad[oa]|administrador[a]?|tecnico)\w*\s+(de\s+|en\s+)?sistemas|sistemas\s+informaticos",
    "telecomunicaciones": r"telecomunicaci\w*|telecom\b",
    "redes": r"\bredes\b(?!\s+(de\s+)?(agua|humedas|secas|sanitari\w*|electric\w*|alcantarillado|gas|incendio|sociales|contra))|networking|\bnoc\b|fibra\s+optica|\bftth\b|\bcisco\b",
    "ciberseguridad": r"ciberseguridad|seguridad\s+(informatica|de\s+la\s+informacion)|\bsoc\b",
    "infraestructura TI": r"infraestructura\s+(ti|it|tecnologica)|sysadmin|devops|cloud",
    "datos": r"analista\s+de\s+datos|ingenier[oa]\s+de\s+datos|base\s+de\s+datos|data\s+(engineer|analyst|scientist)|\bbi\b",
    "tecnología": r"tecnologias?\s+de\s+(la\s+)?informacion|\btecnologic[oa]s?\b",
    "web": r"\bweb\b|\bqa\b|tester",
}

_COMPILADOS = {k: re.compile(v) for k, v in PATRONES.items()}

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


def coincidencias(*textos: str) -> list[str]:
    """Devuelve las categorías que calzan con el texto (vacío = no es TI)."""
    t = normalizar(" ".join(x for x in textos if x))
    if EXCLUIR.search(t):
        return []
    return [k for k, rx in _COMPILADOS.items() if rx.search(t)]


# Palabras que se usan para buscar en sitios que aceptan búsqueda por texto.
PALABRAS_BUSQUEDA = [
    "informatica",
    "soporte",
    "telecomunicaciones",
    "software",
    "sistemas",
    "redes",
    "programador",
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
