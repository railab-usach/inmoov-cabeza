# Cabeza InMoov clásica (alternativa)

**Ojo: no es la cabeza del lab.** El lab armó la **i2Head**, que es el modelo por defecto del gemelo desde el 17 dic 2026 ([`../i2head`](../i2head/README.md)). La clásica queda como alternativa con `GEMELO_MODELO=clasica`: tiene cráneo y cara, pero cejas, párpados, mejillas, labio y frente son cajas.

| Qué | De dónde |
|---|---|
| Cráneo, cara, mandíbula, ojos, orejas | 12 STL de [AlansRobotLab/inmoov_ros](https://github.com/AlansRobotLab/inmoov_ros), commit `f2ff008` |
| Posición de cada pieza | `inmoov_description/urdf/asm*.urdf.xacro` del mismo repo |
| Cejas, párpados, mejillas, labio y frente | Cajas simples (la cabeza clásica no los tiene) |

- **Licencia:** el diseño InMoov es de Gaël Langevin, CC BY-NC (uso no comercial, con atribución). Por eso las STL **no se suben a este repo**: `bajar.sh` las descarga al construir el contenedor `ros`.
- **Arreglo al original:** su URDF corre la cara 6,37 cm hacia un lado (eje Y). Aquí va hacia adelante (eje X), que es donde calza con el cráneo.
- **Volver a las cajas:** `GEMELO_MODELO=cajas` en `.env`.
