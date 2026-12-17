#!/bin/sh
# Prepare certificates and select the vhost, then hand PID 1 to Nginx.
set -eu

CERT_DIR=/etc/nginx/certs
mkdir -p "$CERT_DIR"

if [ ! -s "$CERT_DIR/server.crt" ] || [ ! -s "$CERT_DIR/server.key" ]; then
    echo "[lab] generating a self-signed certificate"
    openssl req -x509 -nodes -newkey rsa:2048 -days 3650 \
        -keyout "$CERT_DIR/server.key" \
        -out "$CERT_DIR/server.crt" \
        -subj "/C=XX/ST=Lab/L=Lab/O=WebSentinel/CN=localhost" \
        -addext "subjectAltName=DNS:localhost,DNS:bad-nginx,DNS:good-nginx,IP:127.0.0.1" \
        >/dev/null 2>&1
fi

case "${NGINX_MODE:-bad}" in
    bad)
        echo "[lab] starting the insecure vhost"
        cp /etc/nginx/templates/bad.conf /etc/nginx/conf.d/default.conf
        ;;
    good)
        echo "[lab] starting the hardened vhost"
        cp /etc/nginx/templates/good.conf /etc/nginx/conf.d/default.conf
        ;;
    *)
        echo "[lab] unknown NGINX_MODE='${NGINX_MODE}' (expected bad or good)" >&2
        exit 1
        ;;
esac

exec nginx -g 'daemon off;'
