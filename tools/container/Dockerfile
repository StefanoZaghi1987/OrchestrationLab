# The boundary of an unattended run. run_isolated.py builds and starts it.
# BASE must be an image of Debian or Ubuntu with the tools of the project.
ARG BASE=node:22-bookworm
FROM ${BASE}
USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends bash ca-certificates curl git iptables python3 util-linux \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --shell /bin/bash agent \
 && mkdir /in /work && chown agent:agent /work \
 && mkdir -p /out && chmod 700 /out
ARG CLAUDE_VERSION=latest
RUN su agent -c "curl -fsSL https://claude.ai/install.sh | bash -s -- '${CLAUDE_VERSION}'"
COPY entrypoint.sh run_units.py /opt/run/
COPY plugin /opt/run/plugin
ENTRYPOINT ["bash", "/opt/run/entrypoint.sh"]
