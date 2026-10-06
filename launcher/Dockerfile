FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive CARGO_HOME=/opt/cargo RUSTUP_HOME=/opt/rustup PATH=/opt/cargo/bin:$PATH
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl build-essential pkg-config gcc-mingw-w64-x86-64 g++-mingw-w64-x86-64 libfontconfig1-dev libx11-dev libxkbcommon-dev libwayland-dev && rm -rf /var/lib/apt/lists/*
RUN curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs -o /tmp/rustup.sh && sh /tmp/rustup.sh -y --profile minimal --default-toolchain 1.92.0 && rm /tmp/rustup.sh && rustup target add x86_64-pc-windows-gnu
WORKDIR /work
