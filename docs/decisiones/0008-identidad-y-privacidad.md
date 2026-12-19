---
title: "ADR-0008: identidad, memoria y privacidad"
date: 2026-11-24
estado: propuesta
tags: [adr, privacidad, memoria]
---
# ADR-0008: identidad, memoria y privacidad

- **Estado:** propuesta
- **Propone:** Camilo (auditoría del 24 nov 2026)
- **Validado por:** —
- **Evidencia:** README de Balter (identificar por QR o símbolos); mensajes de Balter del 14 y 15 nov (memoria selectiva: guardar «sujeto: Luis, estudiante: mecatrónica» y no la charla completa); arquitectura v2.

## Contexto
Para recordar a alguien, primero hay que saber quién es. La cara y la voz son datos biométricos, es decir, datos personales sensibles: exigen consentimiento expreso. La Ley 21.719 de protección de datos rige en Chile desde el 15 de octubre de 2027 (la postergó la Ley 21.855, del 23 nov 2026; verificado el 18 dic). Además, un modelo chico se confunde si recibe todo el historial: la memoria tiene que ser corta y estructurada, como propuso Balter.

## Opciones
| Opción | A favor | En contra |
|---|---|---|
| QR o símbolos | No es biométrico; es barato y preciso | Poco natural: hay que mostrar un papel |
| Reconocer caras de todos | Muy natural | Guarda biométricos de gente que no consintió |
| Caras solo de integrantes que consienten; visitantes sin biométricos | Natural para el equipo; respeta la ley | Al visitante no lo reconoce si vuelve otro día |

## Decisión
- Solo se reconocen **integrantes** que firmaron su consentimiento; se enrolan desde el panel, con un administrador presente.
- Los **visitantes** se siguen mientras están frente al robot (número de seguimiento, sin guardar biométricos), y su conversación se borra al final del día.
- «Soy X» no da permisos: decirlo no basta para que el robot guarde a alguien.
- La memoria es una **ficha por persona** con hechos cortos (nombre, carrera, de qué hablaron), no la charla completa. La escribe el LLM al cerrar cada conversación.
- El QR queda para que un visitante dé su consentimiento.

## Cómo se valida
Una revisión: después de un día de feria, la base no debe tener vectores de caras de ningún visitante.

Relacionado: [ADR-0004](0004-vision.md) · [índice](README.md)
