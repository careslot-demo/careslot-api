# ---- Stage 1: builder - install dependencies into a virtualenv ----
# Pinned base image (spec R3). Never use :latest.
# Before go-live, append the digest:  python:3.13-slim-trixie@sha256:<digest>
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
# pip is only needed to build the venv. Remove it so it isn't shipped:
# pip bundles its own old copies of other libraries (e.g. setuptools' pkg_resources).
RUN pip install -r requirements.txt \
 && pip uninstall -y pip


# ---- Stage 2: runtime - only what the app needs to run ----
FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Pick up OS security fixes, remove the base image's pip (nothing is installed
# at runtime), and create an unprivileged user (spec R2).
RUN apt-get update \
 && apt-get upgrade -y \
 && rm -rf /var/lib/apt/lists/* \
 && /usr/local/bin/python -m pip uninstall -y pip \
 && groupadd --system --gid 10001 careslot \
 && useradd --system --uid 10001 --gid careslot --no-create-home --shell /usr/sbin/nologin careslot

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
COPY careslot/ careslot/
COPY config.py wsgi.py ./

# Code is owned by root and read-only for the app user.
USER 10001:10001

EXPOSE 8000

# Spec R4: Docker marks the container unhealthy if /health stops answering.
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=3 \
  CMD ["python", "-c", "import urllib.request, sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"]

# Spec R9: stamp the exact commit into the image (label + /health version).
ARG GIT_SHA=unknown
LABEL org.opencontainers.image.title="careslot-api" \
      org.opencontainers.image.revision="${GIT_SHA}"
ENV APP_VERSION="${GIT_SHA}"

# --no-control-socket: gunicorn 27's control interface isn't needed in a container.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--preload", \
     "--no-control-socket", "--access-logfile", "-", "wsgi:app"]
