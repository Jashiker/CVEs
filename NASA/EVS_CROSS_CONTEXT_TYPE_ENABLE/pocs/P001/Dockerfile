FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       build-essential ca-certificates cmake git libc6-dev python3 \
    && rm -rf /var/lib/apt/lists/*

ARG CFS_SOURCE_ARCHIVE_URL=""
ARG CFS_SOURCE_ARCHIVE_SHA256=""

COPY build_target.sh /usr/local/bin/build_target.sh
RUN chmod +x /usr/local/bin/build_target.sh \
    && /usr/local/bin/build_target.sh /opt/cfs

COPY poc /poc
WORKDIR /poc

ENTRYPOINT ["python3", "/poc/poc.py", "--cfs-build-dir", "/opt/cfs/build-native"]
