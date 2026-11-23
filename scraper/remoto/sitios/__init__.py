from . import bne, chiletrabajos, computrabajo, empleospublicos, laborum, trabajando

SITIOS = {
    "laborum": laborum.scrape,
    "trabajando": trabajando.scrape,
    "chiletrabajos": chiletrabajos.scrape,
    "computrabajo": computrabajo.scrape,
    "bne": bne.scrape,
    "empleospublicos": empleospublicos.scrape,
}
