---
title: Plantilla de especificación de módulo
date: 2026-11-24
tags: [plantilla, especificacion]
---
# Especificación: nombre-del-módulo

> [!NOTE]
> Una especificación describe un módulo con el detalle suficiente para que **otra persona lo programe sin preguntarte nada**: qué entra, qué sale, con qué librerías y versiones, qué variables usa y cómo piensa, en pseudocódigo. Se escribe antes del código y se actualiza cuando el código cambia.

| Campo | Valor |
|---|---|
| Propósito | Una línea: qué hace y para qué |
| Corre en | Equipo, servicio systemd, usuario, versión de Python |
| Etapa | E0–E4 ([etapas](../etapas.md)) |
| Decisiones que lo rigen | ADR-00XX |
| Estado | por escribir · borrador · revisada · implementada |

## Entradas y salidas
| Dirección | Canal | Nombre (tema, endpoint, archivo) | Formato | Frecuencia |
|---|---|---|---|---|
| entra | MQTT | `inmoov/...` | JSON del [contrato](contrato-mqtt.md) | 10 Hz |
| sale | | | | |

## Dependencias
| Librería | Versión fijada | Para qué | Licencia |
|---|---|---|---|

Las versiones salen de la [tabla de versiones](versiones.md); si se cambia una, se cambia allá.

## Configuración
| Variable | Tipo | Por defecto | Unidad | Qué controla |
|---|---|---|---|---|

Todas viven en la [configuración](configuracion.md) y se validan al arrancar.

## Estado interno
Las variables y estructuras que el módulo guarda entre un evento y otro, con su tipo.

## Pseudocódigo
```text
al_iniciar:
    ...
al_recibir(evento):
    ...
cada N ms:
    ...
```

## Errores y modo degradado
Qué hace si falta la red, el servicio de al lado o el hardware.

## Pruebas de aceptación
Cómo se comprueba que funciona: el comando, el dato falso que se inyecta y el resultado esperado.

## Qué aprendes haciéndolo
Para quien tome el reto.

Relacionado: [índice de especificaciones](README.md)
