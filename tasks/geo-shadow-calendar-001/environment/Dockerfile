# VLE solver environment. solution/ and tests/ are never part of this build context.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy \
    pillow \
    opencv-python-headless \
    scipy

WORKDIR /workspace
# Archived originals are available only while building this layer.
# Exclude both clock faces and all image metadata from the solver workspace.
RUN --mount=type=bind,source=assets,target=/capture \
    set -eu; for name in A B; do \
        ffmpeg -nostdin -loglevel error -i "/capture/$name.jpg" -map_metadata -1 \
          -vf 'crop=w=2816:h=1584:x=1920:y=2150:exact=1' -frames:v 1 \
          -c:v png -fflags +bitexact -flags:v +bitexact "/workspace/$name.png"; \
    done

CMD ["sleep", "infinity"]
