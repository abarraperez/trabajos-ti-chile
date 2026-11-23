---
name: buscar-trabajos-ti
description: Busca ofertas de trabajo TI (informática, telecom, soporte, software) en Iquique/Tarapacá o 100% remotas en Chile, en 6 bolsas de empleo.
allowed-tools: Bash(bash ${CLAUDE_SKILL_DIR}/scripts/ejecutar.sh *) Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/resumen.py *)
---

# Buscar trabajos TI (Tarapacá y remotos en Chile)

Usa este skill cuando el usuario pida buscar empleos u ofertas de trabajo de
informática, tecnología, telecomunicaciones, soporte, programación o software
en **Iquique / Alto Hospicio / Región de Tarapacá**, o **remotos / teletrabajo
en Chile**. También cuando pregunte por "ofertas nuevas" de esas búsquedas.

Revisa laborum.cl, trabajando.cl, chiletrabajos.cl, cl.computrabajo.com,
bne.gob.cl y empleospublicos.cl.

## 1. Elegir el perfil

| El usuario pide… | Perfil |
|---|---|
| trabajos en Iquique, Alto Hospicio, Tarapacá, "la I Región" | `tarapaca` |
| trabajos remotos, teletrabajo, home office, "desde la casa" en Chile | `remoto` |
| ambos, o no queda claro | corre los dos, primero `tarapaca` |

Opciones según lo que pida (se pueden combinar):
- solo lo nuevo desde la última vez → `--solo-nuevas`
- todos los rubros, no solo TI → `--todas`
- remoto aceptando híbridos (presencial + remoto) → `--incluir-hibridos`
- un sitio puntual → `--sitios computrabajo,chiletrabajos`

## 2. Ejecutar

```bash
bash ${CLAUDE_SKILL_DIR}/scripts/ejecutar.sh tarapaca --solo-nuevas
```

- La primera vez instala Python, sus dependencias y Chromium; avisa al usuario
  que puede tardar unos minutos.
- Una corrida completa demora ~5 min (tarapaca) o ~10 min (remoto). Córrela en
  segundo plano si tu entorno lo permite, y avisa al usuario.
- La última línea dice `ARCHIVO=<ruta>`: es el resultado (`.txt` con JSON).
- Guarda un historial junto al resultado: así `--solo-nuevas` sabe qué ya vio.
  Los resultados quedan en `./ofertas-ti/` del directorio actual (o en
  `TRABAJOS_TI_SALIDA` si está definida).

## 3. Mostrar el resultado

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/resumen.py <ARCHIVO> [--solo-nuevas]
```

Muestra al usuario esa tabla (fecha, cargo con enlace, empresa, ubicación,
sitio; en remoto también la evidencia de que es remoto). Luego, en 2–4 líneas:
cuántas ofertas y cuántas nuevas, qué destaca (cargos repetidos, empresas,
las más recientes) y la ruta del archivo completo.

Si un sitio aparece como `parcial` o `error`, dilo en una línea sin
dramatizar. **BNE** suele limitar las peticiones seguidas y quedar `parcial`;
no reintentes en bucle: con una corrida al día basta.

## Reglas

- No inventes ofertas ni completes datos que no estén en el archivo.
- No reintentes un sitio bloqueado ni intentes saltar captchas o límites.
- Las fechas relativas ("hace 2 días") ya vienen convertidas a AAAA-MM-DD;
  "hace 1 mes" o "más de 30 días" son aproximadas.
- Para el formato completo del JSON y cómo se decide qué es TI o remoto,
  ver el README del repositorio.
