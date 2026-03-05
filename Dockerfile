# syntax=docker/dockerfile:1

############################
# Builder stage
############################
FROM python:3.11-slim AS builder

ARG LIBOQS_REF=main
ARG PREFIX=/opt/liboqs

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    cmake \
    git \
    ninja-build \
    pkg-config \
    libssl-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /src

# Build liboqs from source
RUN git clone --depth 1 --branch ${LIBOQS_REF} https://github.com/open-quantum-safe/liboqs.git

WORKDIR /src/liboqs
RUN cmake -S . -B build -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_SHARED_LIBS=ON \
    -DCMAKE_INSTALL_PREFIX=${PREFIX} \
 && cmake --build build --parallel \
 && cmake --install build

# Install liboqs-python against the already-installed liboqs
ENV OQS_INSTALL_PATH=${PREFIX}
ENV LD_LIBRARY_PATH=${PREFIX}/lib
RUN python -m pip install --no-cache-dir --upgrade pip setuptools wheel \
 && python -m pip install --no-cache-dir git+https://github.com/open-quantum-safe/liboqs-python.git

############################
# Runtime stage
############################
FROM python:3.11-slim

ARG PREFIX=/opt/liboqs

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    openssl \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder ${PREFIX} ${PREFIX}
COPY --from=builder /usr/local /usr/local

WORKDIR /app
COPY . .
RUN python -m pip install pycryptodome
RUN mkdir public_keys
RUN mkdir output

ENV OQS_INSTALL_PATH=${PREFIX}
ENV LD_LIBRARY_PATH=${PREFIX}/lib
ENV PKG_CONFIG_PATH=${PREFIX}/lib/pkgconfig
ENV CMAKE_PREFIX_PATH=${PREFIX}
ENV PATH=${PREFIX}/bin:${PATH}

CMD ["python3", "main.py"]
