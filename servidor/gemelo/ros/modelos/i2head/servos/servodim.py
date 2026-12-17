"""Cotas de los dos modelos de servo de la i2Head, en mm, con su fuente (las lee modelo_servo.py).

Marco de cada modelo: origen en el eje de salida, a la altura de la cara inferior del cuerpo (el fondo);
+Z = sentido del eje de salida; +X = del eje hacia el extremo lejano del cuerpo.
Qué servo va dónde: inmoov.fr/i2head-for-inmoov (15 × JX PDI-1109MG y 2 × JX PDI-6221MG) e inmoov.fr/eyes-i2
(4 × 1109MG por ojo). El de giro del cuello, según Vicente (17 dic 2026), es «rojo, 20 kg·cm, 270°», dentro
de la nuca: marca sin confirmar, se dibuja con el 6221MG (mismo formato estándar).
Supuesto = no sale de una ficha ni se midió: se tomó del servo de igual formato que sí tiene dibujo.
"""

DIM = {
    # JX PDI-1109MG (9 g, metálico): mismo formato que el SG90 / MG90S de TowerPro.
    "JX-PDI-1109MG": {
        "L": 23.2, "W": 12.0,                # largo × ancho del cuerpo: fichas de JX (probuild-uk.co.uk, druav.com); servodatabase.com 0,91 × 0,47 in
        "H": 22.7,                           # alto del cuerpo hasta la tapa: dibujo del SG90 (TowerPro, mismo formato 9 g)
        "H_total": 24.8,                     # alto 24,8 mm de la ficha del 1109MG = hasta la tapa redonda del eje
        "a": 5.9,                            # eje a 5,9 mm del extremo: supuesto (formato SG90/MG90S)
        "z_oreja": 15.9, "t_oreja": 2.5,     # cara inferior de las orejas a 16 mm del fondo (dibujo SG90); espesor supuesto
        "span": 32.2,                        # orejas de punta a punta: 32,2 mm (dibujo SG90)
        "paso_agujeros": 28.0,               # medido en las piezas impresas: 28,0 mm en Eye-*-BaseV5 y ForHeadSupportV2
        "agujeros_y": [0.0], "d_agujero": 2.0,
        "boss_d": 11.8, "spline_d": 4.8, "z_spline": 27.8},  # tapa del eje y estriado; 31 mm con brazo (dibujo SG90)
    # JX PDI-6221MG (20 kg·cm, 62 g): formato estándar, como el MG996R de TowerPro.
    "JX-PDI-6221MG": {
        "L": 40.5, "W": 20.2,                # 40,5 × 20,2 × 38 mm: ficha del 6221MG en tiendas; servodatabase.com 1,59 × 0,80 × 1,50 in
        "H": 38.0,
        "H_total": 39.5,
        "a": 11.1,                           # eje a 11,1 mm del extremo: inferido de la varilla de la mandíbula sobre SkullServoFixV5
                                             # (calza también con el ServoGearV2 a través del servoAdapterV1)
        "z_oreja": 28.0, "t_oreja": 2.5,     # orejas 7,5 mm bajo la tapa: dibujo del MG996R (TowerPro: 40,3 / 53,6 / 26,6 / 36,6 mm); supuesto
        "span": 54.0,                        # orejas de punta a punta: MG996R 53,6 mm; supuesto
        "paso_agujeros": 48.5,               # medido en SkullServoFixV5 (48,5 × 9,5 mm) y servoAdapterV1 (49,1 × 10,1)
        "agujeros_y": [-4.9, 4.9], "d_agujero": 4.4,
        "boss_d": 13.0, "spline_d": 5.9, "z_spline": 43.5},
}
