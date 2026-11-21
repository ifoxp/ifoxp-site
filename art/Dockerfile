# Blender for the art pipeline. The host has no GPU and no Blender, so every
# scene is built, baked and exported inside this image, on CPU.
FROM ubuntu:26.04
RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends blender=5.0.1* python3 python3-numpy \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /w/art
