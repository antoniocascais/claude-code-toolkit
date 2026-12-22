FROM alpine:3.22

RUN apk upgrade --no-cache \
 && apk add --no-cache python3 py3-fonttools py3-brotli rsvg-convert font-inter fontconfig

COPY scripts/render.py /usr/local/bin/render.py

# fontconfig insists on a writable cache; /tmp is the only one at runtime.
ENV XDG_CACHE_HOME=/tmp

# Overridden by `make render` with the caller's uid, so output files are theirs.
USER nobody
ENTRYPOINT ["python3", "-I", "/usr/local/bin/render.py"]
