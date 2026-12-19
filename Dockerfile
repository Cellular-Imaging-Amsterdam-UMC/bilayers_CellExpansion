# Fully qualified, so engines without short-name resolution (Podman) build it as Docker does.
# The base of the original W_CellExpansion v2.0.3 image: the BIAFLOWS workflow needs Python 3.7.
FROM docker.io/library/python:3.7-bullseye

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
# Debian 11 (bullseye) is end of life: its packages are now on archive.debian.org
RUN sed -i 's|http://deb.debian.org|http://archive.debian.org|g' /etc/apt/sources.list
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

# >>> tool layer: install the wrapped workflow, pinned (filled in per workflow)
# W_CellExpansion v2.0.3 (https://github.com/TorecLuik/W_CellExpansion), installed as its own
# Dockerfile does: Cytomine python client v2.7.3, BIAFLOWS utilities v0.9.2 (libgeos-dev for
# Shapely), the workflow's dependencies. requirements-tool.txt pins every package to the version in
# the published original image (torecluik/w_cellexpansion:v2.0.3, pip freeze), where the source
# Dockerfile left some unpinned (imagecodecs, the utilities' dependencies).
RUN apt-get update && apt-get install -y --no-install-recommends libgeos-dev && rm -rf /var/lib/apt/lists/*
COPY requirements-tool.txt /opt/tool/requirements-tool.txt
RUN pip install -r /opt/tool/requirements-tool.txt \
    && pip install --no-deps "git+https://github.com/cytomine-uliege/Cytomine-python-client.git@v2.7.3" \
    && git clone --depth 1 --branch v0.9.2 https://github.com/Neubias-WG5/biaflows-utilities.git /tmp/biaflows-utilities \
    && pip install --no-deps /tmp/biaflows-utilities \
    && chmod +x /tmp/biaflows-utilities/bin/* && cp /tmp/biaflows-utilities/bin/* /usr/bin/ \
    && rm -rf /tmp/biaflows-utilities
# the original BIAFLOWS wrapper and algorithm, unchanged (the descriptor BiaflowsJob reads is
# written from config.yaml at run time by bilayers_auto's biaflows_tool, see wrapper.py)
COPY biaflows/ /app/biaflows/
# <<< tool layer

# --- bilayers layer: spec parsing, OME-Zarr conversion, RO-Crate ---
# The tool's Python is 3.7, so bilayers_auto gets its own Python 3.12 environment. uv (which
# installs that Python) needs Python >= 3.8 to be pip-installed, so its static binary is copied
# from its pinned image.
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /usr/local/bin/uv
ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python
RUN uv venv /opt/bilayers --python 3.12 \
    && uv pip install --no-cache --python /opt/bilayers/bin/python "bilayers-auto-container @ git+https://github.com/NL-BioImaging/bilayers-auto-container.git@v0.3.0" \
    && chmod -R a+rX /opt/bilayers /opt/uv-python

LABEL org.opencontainers.image.title="bilayers_CellExpansion" \
      org.opencontainers.image.description="bilayers workflow container for CellExpansion (W_CellExpansion v2.0.3), generated using bilayers-auto-container (https://github.com/NL-BioImaging/bilayers-auto-container)" \
      org.opencontainers.image.source="https://github.com/Cellular-Imaging-Amsterdam-UMC/bilayers_CellExpansion" \
      org.opencontainers.image.licenses="GPL-3.0"

# folder (in the build context) holding this workflow's config.yaml
ARG WORKFLOW_DIR=.
COPY ${WORKFLOW_DIR}/config.yaml wrapper.py /app/
RUN mkdir -p /data/in /data/out
WORKDIR /app
ENTRYPOINT ["/opt/bilayers/bin/python", "/app/wrapper.py"]
