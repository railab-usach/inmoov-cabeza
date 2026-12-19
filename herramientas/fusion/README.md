# Ensamble del gemelo en Fusion

Arma la cabeza i2Head en Autodesk Fusion con subensambles (cuello y base, cráneo, boca y cara, ojos), un componente por pieza, joints en cada articulación, grupos rígidos y enlaces de movimiento para los pistones. La fuente de verdad es el gemelo: `servidor/gemelo/ros/modelos/i2head/ensamble/*.yaml`.

1. `resolver.py`: lee el ensamble del repo y escribe `ensamble_resuelto.json` (pose de cada malla y cada joint) en la carpeta `FUSION_TRABAJO` (por defecto `~/inmoov-fusion`).
2. `build.py`: se corre dentro de Fusion (Utilidades → Scripts, o el MCP de Fusion). Crea el documento «InMoov i2Head - ensamble» o re-sincroniza solo lo que cambió.
3. `interferencias.py` y `aire.py`: fuera de Fusion, miden choques entre mallas y piezas que no apoyan en nada (Fusion no analiza interferencias entre mallas).

Las mallas oficiales se bajan con `bajar.sh`; las del lab (cuello de Vicente) no son públicas.
