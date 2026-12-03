FROM ubuntu:24.04

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    cowsay \
    fortune-mod \
    fortunes-min \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --no-create-home --home-dir /app --shell /usr/sbin/nologin wisecow

WORKDIR /app

COPY --chown=wisecow:wisecow app/wisecow.sh /app/wisecow.sh
RUN chmod 0555 /app/wisecow.sh

ENV PATH="/usr/games:/usr/bin:${PATH}"

USER 10001:10001
EXPOSE 4499

CMD ["/app/wisecow.sh"]
