# Piezas del lab (no públicas)

Aquí **no hay mallas**: esta carpeta vacía es la que se monta en el contenedor `ros` cuando no hay otra. Las STL de la base del cuello que diseñó Vicente son del RAI Lab y no se publican ni se bajan de internet.

| Archivo que espera el gemelo | Pieza |
|---|---|
| `01_PistonBaseSideModificado.stl` | Base de los pistones laterales (va en el horn de cada servo lateral) |
| `02_SoporteServoCuello.stl` | Soporte de cada servo del cuello (se dibuja 3 veces) |
| `03_SoporteEstructuralServoCuello.stl` | Placas rojas que sostienen los servos (2 veces) |
| `04_SoporteGeneralCabeza.stl` | Base del cuello, sobre la mesa |
| `05_SoporteColumnaCervical_alta.stl` | Bloque azul **alto** (el que se usa hoy) donde se apoya la columna `NeckV3`: en el Drive se llama «05 - Soporte Columna Cervical Modificado.stl». Si falta, se dibuja la original de abajo y el log lo avisa |
| `05_SoporteColumnaCervical.stl` | Bloque azul original (la del Drive): solo de reemplazo |
| `06_TapaTraseraSoporteGeneralCabeza.stl` | Tapa trasera de la base |

Están en el Drive del lab, carpeta «Piezas modificadas».

## La pieza azul alta es la real
Vicente hizo la pieza azul (05) **más alta** porque con la original los dos tornillos que mueven el cuello quedaban a tope. Su STL ya está en el Drive del lab («Piezas modificadas / 05 - Soporte Columna Cervical Modificado.stl», 18 dic 2026) y el gemelo se armó con ella:
- Mide 54,74 mm de alto (la original, 24,73), con la misma huella. El asiento de `NeckV3` (la cara de arriba, curva) sube **30,0 mm** y suma un bloque bajo la lengüeta de `NeckV3`.
- Por eso la base del cuello queda 28,45 mm más abajo que con la original (respecto de la cabeza) y los pistones quedan en b = 41,3 mm (laterales) y 43,4 mm (frontal): dentro de su rosca, con ±20° de cabeza enteros.
- Los agujeros de la columna (Ø4,0) ahora miden 51 mm de largo. El gemelo pone un **M3x65** con tuerca (supuesto: el lab solo compra M3 de hasta 25 mm); falta saber qué usó Vicente.
- Para el servidor: copia esa STL con el nombre `05_SoporteColumnaCervical_alta.stl` (reemplaza a la aproximación de antes, la original estirada 34 mm) y reinicia `ros`. Tampoco va a git.

## Cómo dárselas al gemelo
1. Copia las STL a una carpeta del servidor **fuera del repo**, por ejemplo `/srv/inmoov-lab/cuello`.
2. En `servidor/gemelo/.env` pon `GEMELO_PIEZAS_LAB=/srv/inmoov-lab/cuello`.
3. `docker compose up -d ros` (no hace falta reconstruir: el URDF se arma al arrancar).

Si falta alguna, `generar_urdf.py` la omite y lo dice en `docker compose logs ros`; el resto del cuello (piezas oficiales) se dibuja igual. Por si alguien las deja aquí por error, `.gitignore` impide subir STL de esta carpeta.
