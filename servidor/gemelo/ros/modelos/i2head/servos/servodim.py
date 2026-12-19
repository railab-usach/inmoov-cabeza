"""Cotas de los modelos de servo de la i2Head del RAI Lab, en mm, con su fuente (las lee modelo_servo.py).

Marco de cada modelo: origen en el eje de salida, a la altura de la cara inferior del cuerpo (el fondo);
+Z = sentido del eje de salida; +X = del eje hacia el extremo lejano del cuerpo.
Qué servo va dónde (doc del lab «02 - Diagrama eléctrico», TABLA 1 de materiales ocupados y TABLA 2 por código,
revisado el 18 dic 2026): los 15 de la cara (códigos 04-18: ojos, párpados, cejas, frente, mejillas y labio) son
TowerPro MG90S; la mandíbula (19) y el giro del cuello (20) son el servo digital rojo de 20 kg·cm y 270° (sin
marca), y los 3 del cuello (01-03) son MG996R. El tutorial de inmoov.fr pide JX PDI-1109MG y JX PDI-6221MG: la
lista de compra del lab los da como «o equivalentes», pero lo montado es lo de arriba.
Supuesto = no sale de una ficha ni se midió: se tomó del servo de igual formato que sí tiene dibujo.
"""

# Cotas del formato «grande» (40 × 20 mm, orejas a 48-49 mm): las del JX PDI-6221MG, que sirven de aproximación
# documentada para el servo rojo de 20 kg·cm (sin marca ni ficha) y para el MG996R (misma huella).
_FORMATO_GRANDE = {
    "L": 40.5, "W": 20.2,                    # 40,5 × 20,2 × 38 mm: ficha del 6221MG en tiendas; servodatabase.com 1,59 × 0,80 × 1,50 in
    "H": 38.0,
    "H_total": 39.5,
    "a": 11.1,                               # eje a 11,1 mm del extremo: inferido de la varilla de la mandíbula sobre SkullServoFixV5
                                             # (calza también con el ServoGearV2 a través del servoAdapterV1)
    "z_oreja": 28.0, "t_oreja": 2.5,         # orejas 7,5 mm bajo la tapa: dibujo del MG996R (TowerPro: 40,3 / 53,6 / 26,6 / 36,6 mm); supuesto
    "span": 54.0,                            # orejas de punta a punta: MG996R 53,6 mm; supuesto
    "paso_agujeros": 48.5,                   # medido en SkullServoFixV5 (48,5 × 9,5 mm) y servoAdapterV1 (49,1 × 10,1)
    "agujeros_y": [-4.9, 4.9], "d_agujero": 4.4,
    "boss_d": 13.0, "spline_d": 5.9, "z_spline": 43.5,
}

DIM = {
    # TowerPro MG90S (13,4 g, engranajes metálicos): los 15 servos de la cara.
    # Ficha TowerPro del MG90S (copia en components101.com/sites/default/files/component_datasheet/MG90S-Datasheet.pdf):
    # cuerpo 22,5 × 12 mm, orejas de punta a punta 32,5 mm, 35,5 mm del fondo a la cara del brazo, «21» del fondo a
    # la oreja (el dibujo no está a escala y no da el paso de los agujeros). Tiendas: 22,8 × 12,2 × 28,5 mm.
    "TowerPro-MG90S": {
        "L": 22.5, "W": 12.0,                # ficha TowerPro MG90S: 22,5 × 12 mm
        "H": 22.7,                           # alto del cuerpo hasta la tapa: formato SG90 (mismo formato 9 g); supuesto
        "H_total": 24.8,                     # hasta la tapa redonda del eje: formato SG90 / JX 1109MG; supuesto
        "a": 5.9,                            # eje a 5,9 mm del extremo: supuesto (formato SG90/MG90S)
        "z_oreja": 15.9, "t_oreja": 2.5,     # SUPUESTO (formato SG90, dibujo TowerPro): la ficha del MG90S acota 21 mm a la oreja
                                             # y 35,5 al brazo, que no cuadra con los 28,5 mm de alto total de las tiendas; con
                                             # 15,9 los alojamientos impresos calzan (revisado el 18 dic 2026). Medir uno real
        "span": 32.5,                        # ficha TowerPro MG90S: 32,5 mm
        "paso_agujeros": 28.0,               # no está en la ficha: medido en las piezas impresas (28,0 mm en Eye-*-BaseV5 y ForHeadSupportV2)
        "agujeros_y": [0.0], "d_agujero": 2.0,
        "boss_d": 11.8, "spline_d": 4.8, "z_spline": 27.8},  # tapa del eje y estriado (formato SG90); tiendas: 28,5 de alto total
    # Servo digital rojo de 20 kg·cm y 270° (mandíbula y giro del cuello; Vicente, 17 dic 2026, y TABLA 1 del lab):
    # sin marca ni ficha, se dibuja con las cotas del JX PDI-6221MG (formato estándar). Aproximación documentada.
    "rojo-20kg-270": dict(_FORMATO_GRANDE),
    # TowerPro MG996R (los 3 del cuello): ficha TowerPro 40,7 × 19,7 × 42,9 mm, 55 g; se dibuja con las mismas cotas
    # (formato estándar) para no mover los servos ya calzados en las cunas de Vicente.
    "TowerPro-MG996R": dict(_FORMATO_GRANDE),
}

# Brazos (horns) que vienen con cada servo. No hay ficha con medidas: todo es SUPUESTO (formato SG90/MG90S y disco
# del MG996R) hasta medirlos con pie de metro (el lab tampoco tiene medidas: doc «01 - Modelos 3D»). Marco de cada
# brazo: origen en la cara exterior del brazo (en «ojo», en la punta del estriado), +Z = sentido del eje del servo
# hacia afuera, +X = hacia el brazo.
BRAZOS = {
    # 1 aspa del kit del MG90S (cejas, mejillas, labio y frente): agujeros a 8 y 11 mm, los que usan sus piezas.
    "MG90S": {"tipo": "aspa", "largo": 16.0, "ancho": 5.0, "espesor": 1.5, "buje_d": 7.0, "agujeros_r": [8.0, 11.0],
               "d_agujero": 1.2, "z_cara": 0.0, "d_centro": 2.2},
    # Todos los brazos llevan el agujero central del tornillo (d_centro, pasada de M2 o M3) y, si su buje llega al
    # estriado, el agujero estriado (estriado_d = spline_d del servo, estriado_hondo desde la cara del buje hacia el
    # servo): sin ellos el estriado y el tornillo se dibujaban dentro de un buje macizo (choque aparente de 1,3 mm).
    # El mismo brazo, cortado al agujero de 8 mm, como lo dejó el rearmado de los ojos: su cara queda 3,2 mm sobre la
    # punta del estriado (dibujo del SG90: 31 mm con brazo frente a 27,8 del estriado) y el buje baja 3 mm.
    "MG90S_ojo": {"tipo": "aspa", "largo": 10.3, "ancho": 4.6, "espesor": 1.6, "buje_d": 7.0, "agujeros_r": [8.0],
                   "d_agujero": 1.5, "z_cara": 3.2, "buje_abajo": 3.0, "d_centro": 2.2,
                   "estriado_d": DIM["TowerPro-MG90S"]["spline_d"], "estriado_hondo": 3.0},  # el estriado (3 mm) entra entero
    # Disco del servo rojo de 20 kg (mandíbula): Ø24 × 2,5 mm con buje Ø9 de 2,5 mm hacia el servo (supuesto).
    "disco_rojo-20kg": {"tipo": "disco", "d": 24.0, "espesor": 2.5, "buje_d": 9.0, "buje_alto": 2.5, "d_centro": 3.2},
    # Bocina en cruz del servo rojo de 20 kg (giro del cuello): 2 brazos de 19 × 5 × 1,6 mm que calzan en el rebaje de
    # 1,6 mm del servoHornAdapterV1, agujeros a 7,4 mm (los 4 d1,5 del adaptador; pasada para ST2,2) y buje Ø9 hacia el
    # servo con el agujero estriado (estriado del formato grande, Ø5,9 × 4 mm). Medidas supuestas (no hay ficha).
    # Marco: origen en la cara exterior de los brazos, +Z = eje del servo hacia afuera, +X = un brazo.
    "cruz_rojo-20kg": {"tipo": "cruz", "largo": 19.0, "ancho": 5.0, "espesor": 1.6, "buje_d": 9.0, "buje_alto": 4.2,
                       "agujeros_r": [7.4], "d_agujero": 2.3, "d_centro": 3.2,
                       "estriado_d": _FORMATO_GRANDE["spline_d"], "estriado_hondo": 3.75},
}
