# FreeCAD 1.0.x headless (freecadcmd only, no GUI) for the enclosure build.
#
# Both the base image and the FreeCAD package are pinned so `make build`
# produces the same enclosure from the same FCStd. The Makefile passes the
# pins as build args; the defaults below match the Makefile.
#
# Debian security updates can supersede the pinned package revision on the
# mirrors. If `make setup` fails with "Version ... not found", bump
# FREECAD_DEB_VERSION in the Makefile to the revision that
# `apt-cache policy freecad-python3` shows, keeping it at 1.0.x.
#
# No sudo is used anywhere. The container runs as the host user
# (docker run -u UID:GID), never as root.

ARG DEBIAN_IMAGE=debian:trixie-20261123-slim
FROM ${DEBIAN_IMAGE}

ARG FREECAD_DEB_VERSION=1.0.0+dfsg-8+deb13u3

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        "freecad-python3=${FREECAD_DEB_VERSION}" \
 && rm -rf /var/lib/apt/lists/*

# Fail the image build unless FreeCAD reports a 1.0.x version.
RUN HOME=/tmp freecadcmd --version | tee /tmp/fc-version \
 && grep -q '^FreeCAD 1\.0\.' /tmp/fc-version \
 && rm /tmp/fc-version

# freecadcmd 1.0 segfaults at startup when the UID has no passwd entry,
# which is the case for `docker run -u $(id -u):$(id -g)`. The entrypoint
# adds an entry for the runtime UID, so /etc/passwd is writable by anyone
# in this throwaway build container. It also creates HOME so FreeCAD can
# save its user config.
RUN chmod 0666 /etc/passwd \
 && printf '%s\n' \
      '#!/bin/sh' \
      'set -e' \
      ': "${HOME:=/tmp/home}"' \
      'export HOME' \
      'if ! id -un >/dev/null 2>&1; then' \
      '  echo "builder:x:$(id -u):$(id -g)::${HOME}:/bin/sh" >> /etc/passwd' \
      'fi' \
      'mkdir -p "${HOME}/.config/FreeCAD"' \
      'exec freecadcmd "$@"' \
      > /usr/local/bin/freecad-entrypoint \
 && chmod 0755 /usr/local/bin/freecad-entrypoint

ENV HOME=/tmp/home
WORKDIR /work
ENTRYPOINT ["/usr/local/bin/freecad-entrypoint"]
