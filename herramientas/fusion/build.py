import os
# Arma el ensamble i2Head en Fusion (se ejecuta dentro de Fusion vía exec). Idempotente por atributos.
import json, sys, math, time
import adsk.core, adsk.fusion
F = os.environ.get("FUSION_TRABAJO", os.path.expanduser("~/inmoov-fusion"))
sys.path.insert(0, F + "/scripts")
import importlib, nombres; importlib.reload(nombres)
NOMBRE = "InMoov i2Head - ensamble"
GA = "i2head"
app = adsk.core.Application.get()

def documento():
    for i in range(app.documents.count):
        d = app.documents.item(i)
        if d.name.startswith(NOMBRE):
            if not d.isActive:
                d.activate()
            des = adsk.fusion.Design.cast(d.products.itemByProductType("DesignProductType"))
            assert des.rootComponent.name.startswith(NOMBRE[:6]) or True
            return d, des
    raise RuntimeError("no encuentro el documento " + NOMBRE)

def datos():
    return json.load(open(F + "/ensamble_resuelto.json", encoding="utf-8"))

def matriz(M):
    m = adsk.core.Matrix3D.create()
    a = [M[i][j] for i in range(4) for j in range(4)]
    for i in (3, 7, 11):
        a[i] /= 10.0  # mm -> cm
    m.setWithArray(a)
    return m

def hijo(padre, nombre):
    for i in range(padre.occurrences.count):
        o = padre.occurrences.item(i)
        if o.component.name == nombre:
            return o
    o = padre.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    o.component.name = nombre
    return o

def ojo_de(nombre):
    n = nombre
    if "Eye-L" in n or "izq" in n:
        return "Ojo izquierdo"
    if "Eye-R" in n or "der" in n:
        return "Ojo derecho"
    return None

def padre_de(des, p, tornillo):
    root = des.rootComponent
    sub = hijo(root, nombres.SUB[p["sub"]]).component
    if p["sub"] == "ojos":
        lado = ojo_de(p["nombre"])
        if lado:
            sub = hijo(sub, lado).component
    if tornillo:
        sub = hijo(sub, "Tornillería – " + sub.name).component
    return sub

def apariencias(des, colores):
    lib = app.materialLibraries.item(0)
    base = lib.appearances.itemByName("Plástico - Mate (blanco)")
    acero = lib.appearances.itemByName("Acero inoxidable - Satinado")
    out = {}
    for g, rgba in colores.items():
        nom = "i2_" + g
        a = des.appearances.itemByName(nom)
        if not a:
            a = des.appearances.addByCopy(acero if g == "perno" else base, nom)
            r, gg, b, al = [float(v) for v in rgba.split()]
            for k in range(a.appearanceProperties.count):
                pr = a.appearanceProperties.item(k)
                if pr.objectType == adsk.core.ColorProperty.classType() and pr.id in ("opaque_albedo", "generic_diffuse", "metal_color"):
                    pr.value = adsk.core.Color.create(int(r * 255), int(gg * 255), int(b * 255), 255)
        out[g] = a
    return out

def componentes_por_archivo(des):
    out = {}
    for c in des.allComponents:
        at = c.attributes.itemByName(GA, "archivo")
        if at:
            out[at.value] = c
    return out

def piezas_puestas(des):
    out = set()
    for o in des.rootComponent.allOccurrences:
        at = (o.nativeObject or o).attributes.itemByName(GA, "pieza")
        if at:
            out.add(at.value)
    return out

def poner(subs, solo_tornillos=None, limite=1000):
    doc, des = documento()
    d = datos()
    ap = apariencias(des, d["colores"])
    porarch = componentes_por_archivo(des)
    hechas = piezas_puestas(des)
    n = 0; t0 = time.time(); nuevas = 0
    lista = []
    if solo_tornillos in (None, False):
        lista += [(p, False) for p in d["piezas"]]
    if solo_tornillos in (None, True):
        lista += [(p, True) for p in d["tornillos"]]
    for p, esT in lista:
        clave = ("T:" if esT else "") + p["nombre"]
        if p["sub"] not in subs or clave in hechas:
            continue
        if n >= limite:
            break
        padre = padre_de(des, p, esT)
        T = matriz(p["M"])
        comp = porarch.get(p["archivo"])
        if comp is None:
            o = padre.occurrences.addNewComponent(T)
            comp = o.component
            comp.name = nombres.nombre_componente(p, p["archivo"])
            mb = comp.meshBodies.add(F + "/mallas/" + p["archivo"], adsk.fusion.MeshUnits.MillimeterMeshUnit)
            body = mb.item(0)
            body.name = p["archivo"][:-4]
            body.appearance = ap[p["grupo"]]
            body.displayOverrides.isSuppressFaceGroupColors = True
            body.displayOverrides.isSuppressTriangleEdges = True
            comp.attributes.add(GA, "archivo", p["archivo"])
            porarch[p["archivo"]] = comp
            nuevas += 1
        else:
            o = padre.occurrences.addExistingComponent(comp, T)
        o.attributes.add(GA, "pieza", clave)
        o.attributes.add(GA, "eslabon", p["eslabon"])
        o.attributes.add(GA, "grupo", p["grupo"])
        n += 1
    print(f"puestas {n} ocurrencias ({nuevas} mallas nuevas) en {time.time()-t0:.1f} s")

def vista(ojo=(1, -1, 0.6), objetivo=None, fit=True):
    v = app.activeViewport
    cam = v.camera
    cam.isFitView = False
    tgt = adsk.core.Point3D.create(*(objetivo or (0, 3, -5)))
    cam.target = tgt
    cam.eye = adsk.core.Point3D.create(tgt.x + ojo[0] * 100, tgt.y + ojo[1] * 100, tgt.z + ojo[2] * 100)
    cam.upVector = adsk.core.Vector3D.create(0, 0, 1)
    v.camera = cam
    if fit:
        v.fit()
    v.refresh()

def captura(ruta, ojo=(1, -1, 0.6), w=1200, h=900):
    vista(ojo)
    app.activeViewport.saveAsImageFile(ruta, w, h)

def limpiar_vista():
    doc, des = documento()
    for c in des.allComponents:
        for i in range(c.meshBodies.count):
            b = c.meshBodies.item(i)
            b.displayOverrides.isSuppressFaceGroupColors = True
            b.displayOverrides.isSuppressTriangleEdges = True

def prefijar_tornillos():
    doc, des = documento()
    n = 0
    for o in des.rootComponent.allOccurrences:
        nat = o.nativeObject or o
        at = nat.attributes.itemByName(GA, "pieza")
        if at and nat.sourceComponent.name.startswith("Tornillería") and not at.value.startswith("T:"):
            at.value = "T:" + at.value; n += 1
    print("prefijados", n)

# ---------- Eslabones, grupos rígidos, joints ----------
REP = {"base": "SoporteGeneralCabeza", "cabeza": "LowBackV5", "cuello_der": "MainGearV2",
       "ojo_izq_lateral": "Eye-L-AllPartsV2#11", "ojo_der_lateral": "Eye-R-AllPartsV2#11"}

def ocurrencias(des):
    """clave -> (proxy raíz, eslabón)"""
    out = {}
    for o in des.rootComponent.allOccurrences:
        nat = o.nativeObject or o
        at = nat.attributes.itemByName(GA, "pieza")
        if at:
            out[at.value] = (o, nat.attributes.itemByName(GA, "eslabon").value)
    return out

def por_eslabon(des):
    occ = ocurrencias(des)
    g = {}
    for clave, (o, e) in occ.items():
        g.setdefault(e, []).append((clave, o))
    return g

def representante(des, eslabon, g=None):
    g = g or por_eslabon(des)
    if eslabon in REP:
        for k, o in g[eslabon]:
            if k == REP[eslabon]:
                return o
    for k, o in g[eslabon]:
        if not k.startswith("T:") and not k.startswith(("servo_", "brazo_")):
            return o
    return g[eslabon][0][1]

def grupos_rigidos():
    doc, des = documento()
    root = des.rootComponent
    g = por_eslabon(des)
    hechos = {root.rigidGroups.item(i).name for i in range(root.rigidGroups.count)}
    for e, lista in sorted(g.items()):
        nombre = "Eslabón " + e
        if len(lista) < 2 or nombre in hechos:
            continue
        col = adsk.core.ObjectCollection.create()
        for k, o in lista:
            col.add(o)
        rg = root.rigidGroups.add(col, False)
        rg.name = nombre
        print(nombre, len(lista))
    b = representante(des, "base", g)
    b.isGrounded = True
    print("fijo:", b.fullPathName)

def cruceta(des):
    """Cruceta virtual del cuello (cabeceo + alabeo), en la raíz: así los dos joints se resuelven donde está el suelo."""
    root = des.rootComponent
    for i in range(root.occurrences.count):
        if root.occurrences.item(i).component.name.startswith("Cruceta"):
            return root.occurrences.item(i)
    o = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    o.component.name = "Cruceta del cuello (virtual: cabeceo + alabeo)"
    mb = o.component.meshBodies.add(F + "/mallas/cruceta_virtual.stl", adsk.fusion.MeshUnits.MillimeterMeshUnit)
    bd = mb.item(0); bd.name = "Cruceta virtual (esfera d6 en la rótula)"
    bd.displayOverrides.isSuppressFaceGroupColors = True
    bd.displayOverrides.isSuppressTriangleEdges = True
    bd.appearance = des.appearances.itemByName("i2_azul")
    return o

def linea_eje(des, nombre, piv_mm, eje, padre, sufijo=""):
    """Línea de construcción del eje dentro del componente del padre (se mueve con él). Devuelve el proxy."""
    comp = padre.component
    sk = None
    for i in range(comp.sketches.count):
        if comp.sketches.item(i).name == "Eje " + nombre + sufijo:
            sk = comp.sketches.item(i)
    if sk is None:
        inv = padre.transform2.copy(); inv.invert()
        p0 = adsk.core.Point3D.create(*[v / 10 for v in piv_mm])
        n = math.sqrt(sum(v * v for v in eje))
        p1 = adsk.core.Point3D.create(*[piv_mm[k] / 10 + 1.0 * eje[k] / n for k in range(3)])
        p0.transformBy(inv); p1.transformBy(inv)
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = "Eje " + nombre + sufijo
        ln = sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(p0), sk.modelToSketchSpace(p1))
        ln.isConstruction = True
    sk.isVisible = False
    ln = sk.sketchCurves.sketchLines.item(0)
    return ln.createForAssemblyContext(padre) if padre.assemblyContext or padre.nativeObject else ln

def junta(des, nombre, occ1, occ2, piv, eje, tipo, lim=None):
    root = des.rootComponent
    if _junta(des, nombre.split(" ")[0]):
        return _junta(des, nombre.split(" ")[0])
    ln = linea_eje(des, nombre.split(" ")[0], piv, eje, occ2)
    geo = adsk.fusion.JointGeometry.createByCurve(ln, adsk.fusion.JointKeyPointTypes.StartKeyPoint)
    inp = root.asBuiltJoints.createInput(occ1, occ2, geo)
    if tipo == "rev":
        inp.setAsRevoluteJointMotion(adsk.fusion.JointDirections.CustomJointDirection, ln)
    elif tipo == "slider":
        inp.setAsSliderJointMotion(adsk.fusion.JointDirections.CustomJointDirection, ln)
    else:
        inp.setAsRigidJointMotion()
    j = root.asBuiltJoints.add(inp)
    j.name = nombre
    if lim and tipo == "rev":
        L = j.jointMotion.rotationLimits
        L.isMinimumValueEnabled = True; L.minimumValue = lim[0]
        L.isMaximumValueEnabled = True; L.maximumValue = lim[1]
    if lim and tipo == "slider":
        L = j.jointMotion.slideLimits
        L.isMinimumValueEnabled = True; L.minimumValue = lim[0] / 10
        L.isMaximumValueEnabled = True; L.maximumValue = lim[1] / 10
    return j

def juntas(solo=None):
    doc, des = documento()
    d = datos()
    g = por_eslabon(des)
    A = d["articulaciones"]
    cr = cruceta(des)
    rep = lambda e: representante(des, e, g)
    hechas = []
    def hacer(nombre, c, p, piv, eje, tipo, lim=None):
        if solo and nombre not in solo:
            return
        j = junta(des, nombre, c, p, piv, eje, tipo, lim)
        hechas.append((nombre, j.healthState if hasattr(j, "healthState") else ""))
    # Cuello: joints normales (línea del eje en hijo y padre) por la cruceta virtual de la raíz.
    for n, hijo_o, padre_o in (("cuello_adelante", cr, rep("base")),
                               ("cuello_izq (alabeo; cuello_der acoplado)", rep("cuello_der"), cr)):
        if solo and n not in solo:
            continue
        a = A[n.split(" ")[0]]
        junta_normal(des, n, hijo_o, padre_o, a["pivote_mm"], a["eje"], a["limite_rad"])
        hechas.append((n, "normal"))
    a = A["cuello_giro"]; hacer("cuello_giro", rep("cabeza"), rep("cuello_der"), a["pivote_mm"], a["eje"], "rev", a["limite_rad"])
    for n, a in A.items():
        if n.startswith("cuello"):
            continue
        hacer(n, rep(n), rep(a["padre"]), a["pivote_mm"], a["eje"], "rev", a["limite_rad"])
    for n, b in d["bielas"].items():
        lr = A[b["sigue"]]["limite_rad"]
        ext = sorted([b["mm_por_rad"] * lr[0], b["mm_por_rad"] * lr[1]])
        hacer(n, rep(n), rep(b["padre"]), b["pivote_mm"], b["eje"], "slider", ext)
    print(hechas)

def _junta(des, nombre, proxy=False):
    for c in des.allComponents:
        for j in [c.asBuiltJoints.item(i) for i in range(c.asBuiltJoints.count)] + [c.joints.item(i) for i in range(c.joints.count)]:
            if j.name.split(" ")[0] == nombre:
                if proxy and c != des.rootComponent:
                    occs = des.rootComponent.allOccurrencesByComponent(c)
                    return j.createForAssemblyContext(occs.item(0))
                return j

def _err(m1, m2):
    a, b = m1.asArray(), m2.asArray()
    return max(abs(a[i] - b[i]) * (10 if i in (3, 7, 11) else 1) for i in range(16))

def probar(nombre, valor, eslabon_hijo, piv, eje, otros=("cabeza", "base")):
    """Mueve un joint y compara el eslabón hijo con la rotación/traslación esperada (mm)."""
    doc, des = documento()
    g = por_eslabon(des)
    j = _junta(des, nombre, proxy=True)
    jm = j.jointMotion
    hijo_o = [o for k, o in g[eslabon_hijo]]
    M0 = [o.transform2.copy() for o in hijo_o]
    fijos = [representante(des, e, g) for e in otros if e in g and e != eslabon_hijo]
    F0 = [o.transform2.copy() for o in fijos]
    slider = j.jointMotion.objectType.endswith("SliderJointMotion")
    if slider:
        jm.slideValue = valor / 10
    else:
        jm.rotationValue = valor
    adsk.doEvents()
    R = adsk.core.Matrix3D.create()
    n = math.sqrt(sum(v * v for v in eje))
    if slider:
        R.translation = adsk.core.Vector3D.create(*[valor / 10 * eje[k] / n for k in range(3)])
    else:
        R.setToRotation(valor, adsk.core.Vector3D.create(*eje), adsk.core.Point3D.create(*[v / 10 for v in piv]))
    errs = []
    for o, m0 in zip(hijo_o, M0):
        esp = m0.copy(); esp.transformBy(R)
        errs.append(_err(o.transform2, esp))
    mov_fijos = max([_err(o.transform2, f0) for o, f0 in zip(fijos, F0)] or [0])
    if slider:
        jm.slideValue = 0
    else:
        jm.rotationValue = 0
    adsk.doEvents()
    vuelta = max(_err(o.transform2, m0) for o, m0 in zip(hijo_o, M0))
    return {"joint": nombre, "valor": valor, "err_max": round(max(errs), 4), "fijos_se_movieron": round(mov_fijos, 4), "vuelta_a_cero": round(vuelta, 4)}

def enlaces():
    doc, des = documento()
    root = des.rootComponent
    d = datos()
    hechos = {c.motionLinks.item(i).name for c in des.allComponents for i in range(c.motionLinks.count)}
    for n, b in d["bielas"].items():
        nombre = f"{n} sigue a {b['sigue']}"
        if nombre in hechos:
            continue
        j1 = _junta(des, b["sigue"]); j2 = _junta(des, n)
        comp = j1.parentComponent
        if comp != j2.parentComponent:
            comp = des.rootComponent
            j1 = _junta(des, b["sigue"], True); j2 = _junta(des, n, True)
        inp = comp.motionLinks.createInput(j1, j2)
        inp.valueOne = adsk.core.ValueInput.createByReal(1.0)
        inp.valueTwo = adsk.core.ValueInput.createByReal(abs(b["mm_por_rad"]) / 10)
        inp.isReversed = b["mm_por_rad"] < 0
        ml = comp.motionLinks.add(inp)
        ml.name = nombre
        print(nombre, ml.healthState, ml.valueOne.expression, ml.valueTwo.expression, ml.isReversed)

def probar_enlace(guia, valor):
    doc, des = documento()
    j = _junta(des, guia)
    j.jointMotion.rotationValue = valor
    adsk.doEvents()
    out = {}
    for n in ("piston_frontal", "piston_izq", "piston_der"):
        out[n] = round(_junta(des, n).jointMotion.slideValue * 10, 3)
    j.jointMotion.rotationValue = 0
    adsk.doEvents()
    return out

def probar_enlace2(guia, valor, link_hijo="cuello_der"):
    doc, des = documento()
    g = por_eslabon(des)
    j = _junta(des, guia, proxy=True)
    seg = {e: representante(des, e, g) for e in ("piston_frontal", "piston_izq", "piston_der", link_hijo, "cabeza")}
    T0 = {e: o.transform2.copy() for e, o in seg.items()}
    j.jointMotion.rotationValue = valor
    adsk.doEvents()
    des.computeAll() if hasattr(des, "computeAll") else None
    out = {}
    for e, o in seg.items():
        t0, t1 = T0[e].translation, o.transform2.translation
        v = [10 * (t1.x - t0.x), 10 * (t1.y - t0.y), 10 * (t1.z - t0.z)]
        out[e] = [round(x, 2) for x in v]
    out["slide"] = {n: round(_junta(des, n, True).jointMotion.slideValue * 10, 3) for n in ("piston_frontal", "piston_izq", "piston_der")}
    j.jointMotion.rotationValue = 0
    adsk.doEvents()
    return out

def cuerpo_cruceta():
    doc, des = documento()
    cr = cruceta(des)
    c = cr.component
    if c.meshBodies.count == 0:
        mb = c.meshBodies.add(F + "/mallas/cruceta_virtual.stl", adsk.fusion.MeshUnits.MillimeterMeshUnit)
        b = mb.item(0); b.name = "Cruceta virtual (esfera d6 en la rótula)"
        b.displayOverrides.isSuppressFaceGroupColors = True
        b.displayOverrides.isSuppressTriangleEdges = True
        b.appearance = des.appearances.itemByName("i2_azul")
    print("cruceta con", c.meshBodies.count, "malla")

def borrar_cuello():
    doc, des = documento()
    for c in des.allComponents:
        for i in reversed(range(c.motionLinks.count)):
            c.motionLinks.item(i).deleteMe()
    for n in ("cuello_adelante", "cuello_izq"):
        j = _junta(des, n)
        if j: j.deleteMe()
    sub = hijo(des.rootComponent, "Cuello y base").component
    for i in reversed(range(sub.occurrences.count)):
        if sub.occurrences.item(i).component.name.startswith("Cruceta"):
            sub.occurrences.item(i).deleteMe()
    for c in des.allComponents:
        for i in reversed(range(c.sketches.count)):
            if c.sketches.item(i).name in ("Eje cuello_adelante", "Eje cuello_izq"):
                c.sketches.item(i).deleteMe()
    root = des.rootComponent
    for i in reversed(range(root.sketches.count)):
        s = root.sketches.item(i)
        if s.name.startswith(("Eje cuello_adelante", "Eje cuello_izq")):
            s.deleteMe()


def borrar_juntas():
    doc, des = documento()
    for c in des.allComponents:
        for i in reversed(range(c.motionLinks.count)):
            c.motionLinks.item(i).deleteMe()
    for c in des.allComponents:
        for i in reversed(range(c.asBuiltJoints.count)):
            c.asBuiltJoints.item(i).deleteMe()
        for i in reversed(range(c.joints.count)):
            c.joints.item(i).deleteMe()
    for c in des.allComponents:
        for i in reversed(range(c.sketches.count)):
            if c.sketches.item(i).name.startswith("Eje "):
                c.sketches.item(i).deleteMe()
    print("juntas borradas")

HIJO = {"cuello_adelante": "cuello_der", "cuello_izq": "cuello_der", "cuello_giro": "cabeza"}

def probar_todo(valor=0.12, solo=None):
    d = datos()
    out = []
    for n, a in d["articulaciones"].items():
        if n == "cuello_der" or (solo and n not in solo):
            continue
        out.append(probar(n, valor, HIJO.get(n, n), a["pivote_mm"], a["eje"], otros=("base",)))
    for n, b in d["bielas"].items():
        if solo and n not in solo:
            continue
        out.append(probar(n, 3.0, n, b["pivote_mm"], b["eje"], otros=("base",)))
    for o in out:
        print(o)
    return out


def junta_normal(des, nombre, hijo_o, padre_o, piv, eje, lim):
    """Joint normal (no as-built): línea del eje en el hijo y en el padre, coincidentes."""
    for c in des.allComponents:
        for i in range(c.joints.count):
            if c.joints.item(i).name == nombre:
                return c.joints.item(i)
    l1 = linea_eje(des, nombre.split(" ")[0], piv, eje, hijo_o, " (hijo)")
    l2 = linea_eje(des, nombre.split(" ")[0], piv, eje, padre_o)
    g1 = adsk.fusion.JointGeometry.createByCurve(l1, adsk.fusion.JointKeyPointTypes.StartKeyPoint)
    g2 = adsk.fusion.JointGeometry.createByCurve(l2, adsk.fusion.JointKeyPointTypes.StartKeyPoint)
    root = des.rootComponent
    inp = root.joints.createInput(g1, g2)
    inp.setAsRevoluteJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
    j = root.joints.add(inp)
    j.name = nombre
    L = j.jointMotion.rotationLimits
    L.isMinimumValueEnabled = True; L.minimumValue = lim[0]
    L.isMaximumValueEnabled = True; L.maximumValue = lim[1]
    return j

def fijar(valores):
    doc, des = documento()
    for n, v in valores.items():
        j = _junta(des, n, True)
        if j.jointMotion.objectType.endswith("SliderJointMotion"):
            j.jointMotion.slideValue = v / 10
        else:
            j.jointMotion.rotationValue = v
    adsk.doEvents()

def capturas():
    doc, des = documento()
    P = F + "/"
    captura(P + "i2head_iso.png", (1, -1, 0.6))
    captura(P + "i2head_frente.png", (0, -1, 0.05))
    captura(P + "i2head_lado.png", (1, 0, 0.05))
    mov = {"mandibula": 0.17, "ojo_izq_lateral": 0.17, "ojo_der_lateral": 0.17, "ojo_izq_vertical": -0.2, "ojo_der_vertical": 0.2,
           "parpado_izq_sup": -0.25, "parpado_der_sup": -0.3, "cuello_adelante": 0.3, "cuello_izq": 0.25, "cuello_giro": 0.6,
           "ceja_der": 0.4, "ceja_izq": -0.45}
    fijar(mov)
    captura(P + "i2head_movido_iso.png", (1, -1, 0.6))
    captura(P + "i2head_movido_frente.png", (0, -1, 0.05))
    fijar({k: 0 for k in mov})


def sin_suelo_al_padre(des):
    for o in des.rootComponent.allOccurrences:
        if o.childOccurrences.count and o.isGroundToParent:
            (o.nativeObject or o).isGroundToParent = False

def borrar_grupos(des):
    for c in des.allComponents:
        for i in reversed(range(c.rigidGroups.count)):
            c.rigidGroups.item(i).deleteMe()

def armar_movimiento():
    """Grupos rígidos por eslabón + suelo + 22 joints + 3 enlaces de movimiento, desde ensamble_resuelto.json."""
    doc, des = documento()
    grupos_rigidos()
    juntas()
    enlaces()
    sin_suelo_al_padre(des)

def resincronizar(subs=("cuello", "craneo", "boca_cara", "ojos"), recargar=(), aplicar=True):
    """Re-sincroniza con un ensamble_resuelto.json nuevo (correr antes resolver.py con el repo actualizado).

    - Pieza o tornillo con otra malla (otro archivo): se borra la ocurrencia y poner() la vuelve a crear.
    - Pose distinta (> 0,01 mm o 1e-4 en la rotación): se mueve la ocurrencia.
    - Clave que ya no está en el JSON: se borra. Clave nueva: poner() la agrega.
    - recargar: archivos STL cuyo contenido cambió con el mismo nombre (p. ej. un servo nuevo): se reimporta la malla.
    Antes de mover se borran joints, enlaces y grupos rígidos; al final se rearman con armar_movimiento().
    """
    doc, des = documento()
    d = datos()
    nuevos = {("T:" if "une" in p else "") + p["nombre"]: p for p in d["piezas"] + d["tornillos"]}
    occ = ocurrencias(des)
    mover, cambiar, sobran = [], [], []
    for k, (o, e) in occ.items():
        p = nuevos.get(k)
        nat = o.nativeObject or o
        if p is None:
            if any(k.startswith(x) or True for x in [""]):
                sobran.append(k)
            continue
        if p["sub"] not in subs:
            continue
        arch = nat.component.attributes.itemByName(GA, "archivo")
        if arch is None or arch.value != p["archivo"] or nat.attributes.itemByName(GA, "eslabon").value != p["eslabon"]:
            cambiar.append(k); continue
        if _err(nat.transform2, matriz(p["M"])) > 0.01:
            mover.append(k)
    print(f"mover {len(mover)}, cambiar malla/eslabón {len(cambiar)}, sobran {len(sobran)}, recargar {list(recargar)}")
    if not aplicar or not (mover or cambiar or sobran or recargar):
        return mover, cambiar, sobran
    borrar_juntas(); borrar_grupos(des)
    for k in cambiar + sobran:
        (occ[k][0].nativeObject or occ[k][0]).deleteMe()
    for k in mover:
        occ[k][0].transform2 = matriz(nuevos[k]["M"])
    porarch = componentes_por_archivo(des)
    for a in recargar:
        c = porarch.get(a)
        if c is None: continue
        ap = c.meshBodies.item(0).appearance if c.meshBodies.count else None
        for i in reversed(range(c.meshBodies.count)):
            c.meshBodies.item(i).deleteMe()
        b = c.meshBodies.add(F + "/mallas/" + a, adsk.fusion.MeshUnits.MillimeterMeshUnit).item(0)
        b.appearance = ap
        b.displayOverrides.isSuppressFaceGroupColors = True
        b.displayOverrides.isSuppressTriangleEdges = True
    poner(list(subs))
    armar_movimiento()
    return mover, cambiar, sobran

def mallas_cambiadas():
    """Archivos cuyo contenido difiere de la malla importada en Fusion (n.º de triángulos o caja)."""
    doc, des = documento()
    st = json.load(open(F + "/stats_mallas.json", encoding="utf-8"))
    out = []
    for a, c in componentes_por_archivo(des).items():
        if a not in st or c.meshBodies.count == 0:
            continue
        b = c.meshBodies.item(0)
        tri = b.mesh.triangleCount
        bb = b.boundingBox
        lo = [bb.minPoint.x * 10, bb.minPoint.y * 10, bb.minPoint.z * 10]
        hi = [bb.maxPoint.x * 10, bb.maxPoint.y * 10, bb.maxPoint.z * 10]
        dif = max(abs(lo[k] - st[a]["lo"][k]) for k in range(3)) + max(abs(hi[k] - st[a]["hi"][k]) for k in range(3))
        if tri != st[a]["tri"] or dif > 0.02:
            out.append((a, tri, st[a]["tri"], round(dif, 3)))
    return out

def aplicar_cambios(subs=("cuello", "craneo", "boca_cara", "ojos"), recargar=()):
    """Como resincronizar() pero sin rearmar el movimiento (hacerlo después por partes)."""
    doc, des = documento()
    d = datos()
    nuevos = {("T:" if "une" in p else "") + p["nombre"]: p for p in d["piezas"] + d["tornillos"]}
    occ = ocurrencias(des)
    mover, cambiar, sobran = [], [], []
    for k, (o, e) in occ.items():
        p = nuevos.get(k)
        nat = o.nativeObject or o
        if p is None:
            sobran.append(k); continue
        arch = nat.component.attributes.itemByName(GA, "archivo")
        if arch is None or arch.value != p["archivo"] or nat.attributes.itemByName(GA, "eslabon").value != p["eslabon"]:
            cambiar.append(k); continue
        if _err(nat.transform2, matriz(p["M"])) > 0.01:
            mover.append(k)
    for k in cambiar + sobran:
        (occ[k][0].nativeObject or occ[k][0]).deleteMe()
    occ = ocurrencias(des)
    for k in mover:
        occ[k][0].transform2 = matriz(nuevos[k]["M"])  # proxy de la raíz (subensambles en identidad)
    porarch = componentes_por_archivo(des)
    for a in recargar:
        c = porarch.get(a)
        if c is None: continue
        ap = c.meshBodies.item(0).appearance if c.meshBodies.count else None
        for i in reversed(range(c.meshBodies.count)):
            c.meshBodies.item(i).deleteMe()
        b = c.meshBodies.add(F + "/mallas/" + a, adsk.fusion.MeshUnits.MillimeterMeshUnit).item(0)
        b.name = a[:-4]
        if ap: b.appearance = ap
        b.displayOverrides.isSuppressFaceGroupColors = True
        b.displayOverrides.isSuppressTriangleEdges = True
    print(f"movidas {len(mover)}, cambiadas {len(cambiar)}: {cambiar[:30]}, sobran {len(sobran)}: {sobran[:30]}, recargadas {len(recargar)}")
    poner(list(subs))

def reponer_movidas(subs=("cuello", "craneo", "boca_cara", "ojos")):
    """Borra y vuelve a poner las ocurrencias cuya pose difiere del JSON (más robusto que transform2)."""
    m, c, s = resincronizar(aplicar=False)
    doc, des = documento()
    occ = ocurrencias(des)
    for k in m + c + s:
        (occ[k][0].nativeObject or occ[k][0]).deleteMe()
    poner(list(subs))
    return len(m)
