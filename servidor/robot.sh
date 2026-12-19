#!/usr/bin/env bash
# Enciende, apaga y revisa el robot del servidor (gemelo + simulador) con un solo comando.
#   bash /srv/inmoov-cabeza/servidor/robot.sh estado
# Sin argumentos muestra la ayuda. Pide tu clave de Linux si hace falta (usa sudo para Docker).
set -euo pipefail

AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(dirname "$AQUI")"
APAGADO="$AQUI/.apagado"

dc() { # dc gemelo|simulador …: docker compose de esa carpeta
  local carpeta="$AQUI/$1"; shift
  sudo docker compose --project-directory "$carpeta" -f "$carpeta/compose.yaml" "$@"
}

valor() { sudo sed -n "s/^$2=//p" "$AQUI/$1/.env" | tail -1 | tr -d '"'; }

esperar_red() { # los servicios escuchan en una IP que a veces aparece después de Docker (Tailscale)
  local ip; ip="$(valor gemelo BIND_IP)"
  for _ in $(seq 1 60); do
    ip -o addr show | grep -qF " $ip/" && return 0
    sleep 2
  done
  echo "La dirección de red del robot no apareció en 2 minutos. Revisa Tailscale: systemctl status tailscaled" >&2
  return 1
}

esperar_voz() {
  local puerto; puerto="$(valor simulador VOZ_PUERTO)"
  for _ in $(seq 1 60); do
    curl -s -m 3 -o /dev/null "http://127.0.0.1:${puerto:-8093}/salud" && return 0
    sleep 2
  done
  echo "La voz no respondió en 2 minutos. Mira por qué con: bash $0 registros voz" >&2
  return 1
}

encender() {
  esperar_red
  dc gemelo up -d
  dc simulador up -d
  sudo rm -f "$APAGADO"
  esperar_voz
  estado
}

apagar() {
  sudo touch "$APAGADO"
  dc simulador stop
  dc gemelo stop
  echo "Robot apagado. No vuelve solo al reiniciar el servidor, hasta que corras: bash $0 encender"
}

estado() {
  echo "Servicios:"
  for c in gemelo simulador; do dc "$c" ps -a --format '  {{.Service}}: {{.Status}}'; done
  local puerto; puerto="$(valor simulador VOZ_PUERTO)"
  echo "Conversación: $(curl -s -m 3 "http://127.0.0.1:${puerto:-8093}/salud" || echo 'no responde')"
  echo "Memoria libre: $(awk '/MemAvailable/{printf "%.1f", $2/1048576}' /proc/meminfo) GB de $(awk '/MemTotal/{printf "%.1f", $2/1048576}' /proc/meminfo) GB"
}

actualizar() { # baja lo último del repo, reconstruye lo que cambió y publica las fichas nuevas
  sudo -u "$(stat -c %U "$REPO/.git")" git -C "$REPO" pull --ff-only
  dc gemelo up -d --build
  dc simulador up -d --build
  dc simulador up -d --force-recreate --no-deps web  # el Caddyfile se lee solo al partir
  sudo rm -f "$APAGADO"
  esperar_voz
  publicar
}

publicar() { dc simulador exec -T voz python publicar_libro.py; }

ayuda() {
  cat <<AYUDA
Uso: bash $0 <orden>

  estado        qué está encendido, si puede conversar y cuánta memoria queda
  encender      enciende todo y espera a que pueda conversar
  apagar        apaga todo (y queda apagado aunque se reinicie el servidor)
  reiniciar     apaga y enciende
  actualizar    baja lo último del repo y publica las fichas nuevas
  publicar      revisa las fichas, corre el examen y las publica
  volver        vuelve a las fichas de antes
  turnos        cuántas veces contestó y cuánto demoró
  medir         conversa 20 turnos con una voz de computador y mide el tiempo
  registros [servicio]   los últimos mensajes: voz, borde, web, ros, visor, mqtt o editor
AYUDA
}

case "${1:-}" in
  estado) estado ;;
  encender) encender ;;
  apagar) apagar ;;
  reiniciar) apagar && encender ;;
  actualizar) actualizar ;;
  publicar) publicar ;;
  volver) dc simulador exec -T voz python publicar_libro.py --volver ;;
  turnos) dc simulador exec -T voz python registro.py ;;
  medir) shift; dc simulador exec -T voz python - "$@" < "$AQUI/simulador/herramientas/medir_voz.py" ;;
  registros)
    case "${2:-voz}" in
      voz | borde | web) dc simulador logs --tail 60 "${2:-voz}" ;;
      *) dc gemelo logs --tail 60 "$2" ;;
    esac ;;
  al-prender) # lo usa inmoov.service al encender el servidor
    if [ -e "$APAGADO" ]; then echo "El robot se dejó apagado a propósito"; else encender; fi ;;
  *) ayuda ;;
esac
