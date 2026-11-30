FROM --platform=$BUILDPLATFORM docker.io/lukemathwalker/cargo-chef:latest-rust-slim-trixie AS chef
WORKDIR /build

FROM --platform=$BUILDPLATFORM chef AS planner
COPY . .
RUN cargo chef prepare --recipe-path /recipe.json

FROM --platform=$BUILDPLATFORM chef AS builder
ARG TARGETPLATFORM
RUN case "${TARGETPLATFORM}" in \
    "linux/arm64") echo "aarch64-unknown-linux-gnu" > /target.txt && echo "-C linker=aarch64-linux-gnu-gcc" > /flags.txt ;; \
    "linux/amd64") echo "x86_64-unknown-linux-gnu" > /target.txt && echo "-C linker=x86_64-linux-gnu-gcc" > /flags.txt ;; \
    *) exit 1 ;; \
    esac
RUN export DEBIAN_FRONTEND=noninteractive && \
    apt-get update && \
    apt-get install -yq --no-install-recommends build-essential libclang-19-dev \
    g++-aarch64-linux-gnu binutils-aarch64-linux-gnu \
    g++-x86-64-linux-gnu binutils-x86-64-linux-gnu
RUN rustup target add "$(cat /target.txt)"
COPY --from=planner /recipe.json /recipe.json
RUN RUSTFLAGS="$(cat /flags.txt)" cargo chef cook --target "$(cat /target.txt)" --release --no-default-features --features "sqlite postgres mysql rocks foundationdb s3 redis keep azure nats exchange" --recipe-path /recipe.json
COPY . .
RUN RUSTFLAGS="$(cat /flags.txt)" cargo build --target "$(cat /target.txt)" --release -p gnoppix-mail --no-default-features --features "sqlite postgres mysql rocks foundationdb s3 redis keep azure nats exchange"
RUN mv "/build/target/$(cat /target.txt)/release" "/output"

FROM docker.io/debian:trixie-slim
RUN export DEBIAN_FRONTEND=noninteractive && \
    apt-get update && \
    apt-get install -yq --no-install-recommends ca-certificates curl libcap2-bin && \
    rm -rf /var/lib/apt/lists/* && \
    groupadd -r -g 2000 gnoppixmail && \
    useradd -r -u 2000 -g 2000 -s /usr/sbin/nologin -M gnoppixmail && \
    mkdir -p /etc/gnoppix-mail /var/lib/gnoppix-mail && \
    chown gnoppixmail:gnoppixmail /etc/gnoppix-mail /var/lib/gnoppix-mail
COPY --from=builder --chmod=0755 /output/gnoppix-mail /usr/local/bin/gnoppix-mail
RUN setcap 'cap_net_bind_service=+ep' /usr/local/bin/gnoppix-mail
USER gnoppixmail
WORKDIR /var/lib/gnoppix-mail
VOLUME ["/etc/gnoppix-mail", "/var/lib/gnoppix-mail"]
EXPOSE	443 25 110 587 465 143 993 995 4190 8080
ENV GNOPPIX_MAIL_HEALTHCHECK_URL=https://127.0.0.1:443/healthz/live
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD curl -fsSk "$GNOPPIX_MAIL_HEALTHCHECK_URL" || curl -fsS http://127.0.0.1:8080/healthz/live || exit 1
ENTRYPOINT ["/usr/local/bin/gnoppix-mail"]
CMD ["--config", "/etc/gnoppix-mail/config.json"]
