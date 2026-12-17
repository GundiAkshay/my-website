# WebSentinel lab image.
#
# One image, two vhosts. NGINX_MODE=bad selects the deliberately insecure
# configuration, NGINX_MODE=good selects the hardened one. A self-signed
# certificate is generated at boot so the stack needs no external PKI.
FROM nginx:1.27-alpine

RUN apk add --no-cache openssl

COPY entrypoint.sh /entrypoint.sh
COPY bad-nginx.conf /etc/nginx/templates/bad.conf
COPY good-nginx.conf /etc/nginx/templates/good.conf

COPY html-bad /usr/share/nginx/bad
COPY html-good /usr/share/nginx/good
COPY dotfiles/env /usr/share/nginx/bad/.env
COPY dotfiles/git-config /usr/share/nginx/bad/.git/config

RUN chmod +x /entrypoint.sh

EXPOSE 80 443

ENTRYPOINT ["/entrypoint.sh"]
