# Borde en modo simulador (ADR-0013): el mismo código que la Pi, con la cámara y la voz llegando del navegador.
# Lo levanta servidor/simulador/compose.yaml; no hace falta construirlo a mano.
FROM python:3.12-slim
RUN pip install --no-cache-dir uv==0.14.0
WORKDIR /app/borde
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
# Primero las dependencias (cambian poco: Docker reutiliza esta capa), después el código.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --extra vision --extra sim --no-install-project
COPY herramientas/bajar_modelos.py herramientas/
RUN python herramientas/bajar_modelos.py
COPY inmoov_borde inmoov_borde
RUN uv sync --frozen --no-dev --extra vision --extra sim
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('SIM_PUERTO', '8094') + '/salud', timeout=2)"
CMD ["/app/borde/.venv/bin/python", "-m", "inmoov_borde.sim"]
