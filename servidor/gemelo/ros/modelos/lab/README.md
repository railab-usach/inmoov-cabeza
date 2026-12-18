# Piezas del lab (no públicas)

Aquí **no hay mallas**: esta carpeta vacía es la que se monta en el contenedor `ros` cuando no hay otra. Las STL de la base del cuello que diseñó Vicente son del RAI Lab y no se publican ni se bajan de internet.

| Archivo que espera el gemelo | Pieza |
|---|---|
| `01_PistonBaseSideModificado.stl` | Base de los pistones laterales (va en el horn de cada servo lateral) |
| `02_SoporteServoCuello.stl` | Soporte de cada servo del cuello (se dibuja 3 veces) |
| `03_SoporteEstructuralServoCuello.stl` | Placas rojas que sostienen los servos (2 veces) |
| `04_SoporteGeneralCabeza.stl` | Base del cuello, sobre la mesa |
| `05_SoporteColumnaCervical_alta.stl` | Bloque azul **alto** (el que se usa hoy) donde se apoya la columna `NeckV3`. Si falta, se dibuja la original de abajo y el log lo avisa |
| `05_SoporteColumnaCervical.stl` | Bloque azul original (la del Drive): solo de reemplazo |
| `06_TapaTraseraSoporteGeneralCabeza.stl` | Tapa trasera de la base |

Están en el Drive del lab, carpeta «Piezas modificadas».

## La pieza azul alta es aproximada
Vicente hizo la pieza azul (05) **más alta**: con la original los dos tornillos que mueven el cuello quedan a tope (18 dic 2026). Su STL nuevo todavía no llega, así que `05_SoporteColumnaCervical_alta.stl` es por ahora una **aproximación**: la original con el cuerpo estirado 34 mm y un bloque bajo la lengüeta de `NeckV3`. Los 34 mm salen de la cinemática (los pistones quedan al centro de su rosca) y calzan con la foto de su CAD (+35 ± 5 mm). Tampoco va a git: deriva de una pieza del lab.
- Cuando Vicente mande el STL real, cópialo con ese mismo nombre a la carpeta del servidor y reinicia `ros`. Si su alto no es +34 mm, hay que corregir la base en `../i2head/ensamble.yaml` y las poses de `../i2head/ensamble/cuello.yaml`.

## Cómo dárselas al gemelo
1. Copia las STL a una carpeta del servidor **fuera del repo**, por ejemplo `/srv/inmoov-lab/cuello`.
2. En `servidor/gemelo/.env` pon `GEMELO_PIEZAS_LAB=/srv/inmoov-lab/cuello`.
3. `docker compose up -d ros` (no hace falta reconstruir: el URDF se arma al arrancar).

Si falta alguna, `generar_urdf.py` la omite y lo dice en `docker compose logs ros`; el resto del cuello (piezas oficiales) se dibuja igual. Por si alguien las deja aquí por error, `.gitignore` impide subir STL de esta carpeta.
