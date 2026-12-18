# Nombre en español de cada pieza (por STL base) y de cada subensamble.
ES = {
 "MainGearV2": "Engranaje principal", "RingV2": "Anillo del engranaje", "NeckPlateHighV2": "Placa alta del cuello",
 "NeckPlateV2": "Placa del cuello", "04_SoporteGeneralCabeza": "Soporte general de la cabeza (Vicente 04)",
 "06_TapaTraseraSoporteGeneralCabeza": "Tapa trasera del soporte (Vicente 06)",
 "05_SoporteColumnaCervical_alta": "Soporte columna cervical alto (Vicente 05, +30 mm)",
 "03_SoporteEstructuralServoCuello": "Placa estructural servo cuello (Vicente 03)",
 "02_SoporteServoCuello": "Soporte servo cuello (Vicente 02)",
 "01_PistonBaseSideModificado": "Base de pistón lateral modificada (Vicente 01)",
 "NeckV3": "Columna del cuello", "NeckJointLowerV5": "Rótula inferior del cuello",
 "NeckPistonSideV1": "Husillo lateral", "NeckPistonV2": "Pistón lateral", "NeckPistonFrontV2": "Pistón frontal",
 "NeckPistonBaseFrontV1": "Husillo frontal",
 "servo_JX-PDI-6221MG": "Servo estándar JX PDI-6221MG", "servo_JX-PDI-1109MG": "Microservo JX PDI-1109MG",
 "brazo_1109MG": "Brazo de microservo", "brazo_1109MG_ojo": "Brazo corto de microservo (ojos)",
 "brazo_disco_6221MG": "Disco del servo estándar",
 "servo_TowerPro-MG996R": "Servo TowerPro MG996R", "servo_rojo-20kg-270": "Servo rojo 20 kg·cm 270° (giro)",
 "servo_TowerPro-MG90S": "Microservo TowerPro MG90S", "brazo_MG90S": "Brazo de microservo MG90S",
 "brazo_MG90S_ojo": "Brazo corto de microservo MG90S (ojos)", "brazo_cruz_rojo-20kg": "Bocina en cruz del servo rojo",
 "brazo_disco_rojo-20kg": "Disco del servo rojo (mandíbula)",
 "FaceHolderLeftV5": "Soporte de la cara izq.", "FaceHolderRightV5": "Soporte de la cara der.",
 "GearHolderV3": "Porta engranaje", "EarLockV1": "Traba de oreja", "LowBackV5": "Nuca",
 "TopskullFrontV1": "Cráneo superior frontal", "TopBackskullV4": "Cráneo superior trasero",
 "SkullServoFixV5": "Fijación del servo de giro", "TopskullV5": "Cráneo superior", "ServoGearV2": "Piñón del servo de giro",
 "servoAdapterV1": "Adaptador del servo de giro", "servoHornAdapterV1": "Adaptador de bocina",
 "PCA9685ConnectV2": "Soporte del tablero PCA9685", "JawV5": "Mandíbula", "BottomTeethV1": "Dientes inferiores",
 "JawSupportV2": "Soporte de mandíbula", "UpperLipV2": "Labio superior", "CheekPullerV3": "Tirador de mejilla",
 "EyebrowV3": "Ceja", "ForHeadsV4": "Frente", "EyebrowSupportV3": "Soporte de cejas", "ForHeadSupportV2": "Soporte de frente",
 "JawHingeV4": "Bisagra de mandíbula", "TopTeethV3": "Dientes superiores", "TeethTopHolderV3": "Porta dientes superiores",
 "JawPistonV1NoSupport": "Biela de mandíbula", "Eye-L-BaseV5": "Base del ojo izq.", "Eye-R-BaseV5": "Base del ojo der.",
 "Eye-L-AllPartsV2": "Ojo izq.", "Eye-R-AllPartsV2": "Ojo der.",
 "i02_head_right_eye_vertical_visual_2_mm": "Pupila-cámara der. (Artur)", "i02_head_left_eye_vertical_visual_2_mm": "Pupila-cámara izq. (Artur)",
}
OJO = {"0": "iris", "1": "globo", "2": "marco del globo", "3": "párpado inferior", "4": "párpado superior",
       "5": "biela lateral", "6": "biela vertical", "7": "rótula lateral", "8": "rótula vertical",
       "9": "tirante párpado inf.", "10": "tirante párpado sup.", "11": "eje lateral", "12": "eje vertical",
       "13": "eje principal", "14": "soporte de párpados", "15": "base lateral"}
SUB = {"cuello": "Cuello y base", "craneo": "Cráneo", "boca_cara": "Boca y cara", "ojos": "Ojos"}
CAJA = {"tablero_PCA9685": "Tablero PCA9685 (caja)", "bornera_PCA9685": "Bornera PCA9685 (caja)",
        "pines_servo_PCA9685": "Pines de servo PCA9685 (caja)", "pines_i2c_PCA9685": "Pines I2C PCA9685 (caja)",
        "bocina_servo_giro_brazo": "Brazo de bocina servo de giro (caja)", "bocina_servo_giro_cubo": "Cubo de bocina servo de giro (cilindro)"}
NORMA = {"ISO4762": "Tornillo Allen cilíndrico ISO 4762", "ISO7380": "Tornillo Allen botón ISO 7380",
         "ISO10642": "Tornillo Allen avellanado ISO 10642", "ISO7046": "Tornillo Phillips avellanado ISO 7046",
         "DIN7981": "Autorroscante alomado DIN 7981", "ISO4032": "Tuerca hexagonal ISO 4032", "ISO7089": "Arandela ISO 7089",
         "ISO4026": "Prisionero ISO 4026"}

def nombre_componente(pieza, archivo):
    import re
    base = archivo[:-4]
    if base.startswith("caja_") or base.startswith("cilindro_"):
        clave = re.sub(r"_\d+$", "", pieza["nombre"])
        return CAJA.get(clave, pieza["nombre"]) + f" [{base}]"
    if base.startswith(("tornillo_", "tuerca_", "arandela_")):
        partes = base.split("_")  # tornillo_ISO7380_M3x8 / tuerca_ISO4032_M3
        return f"{NORMA.get(partes[1], partes[1])} {partes[2].replace('x', ' × ')}"
    m = re.match(r"(.+)-c(\d+)$", base)
    if m:
        of, c = m.group(1), m.group(2)
        if of.startswith("Eye-"):
            return f"{ES[of]} {OJO.get(c, 'pieza ' + c)} ({of} c{c})"
        suf = re.search(r"\((.+)\)", pieza["nombre"])
        extra = {"EarLockV1-c0": " der", "NeckPistonFrontV2-c0": ""}.get(base, f" {suf.group(1)}" if suf else f" {c}")
        return f"{ES.get(of, of)}{extra} ({of} c{c})"
    of = base.replace("_alta_aprox", "_alta")
    es = ES.get(of, of)
    return f"{es} ({base})"
