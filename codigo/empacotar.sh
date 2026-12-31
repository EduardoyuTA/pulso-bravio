#!/usr/bin/env bash
# Monta o jogo para publicar (GitHub Pages ou itch.io).
# Uso (na raiz do repositório):  bash codigo/empacotar.sh [versão]
# Gera dist/site/ (pasta pronta para servir) e dist/pulso-bravio-web.zip (com o index.html na raiz,
# como o itch.io pede). A versão vai para o service worker e para o endereço das artes: cada publicação nova limpa o cache antigo
# dos jogadores. Sem versão, usa o commit atual.
set -euo pipefail
cd "$(dirname "$0")/.."
VERSAO="${1:-$(git rev-parse --short HEAD 2>/dev/null || date +%s)}"
rm -rf dist && mkdir -p dist/site
cp -r jogo/. dist/site/
for f in sw.js index.html; do
  sed -i.bak "s/pulso-bravio-v1/pulso-bravio-${VERSAO}/g" "dist/site/$f" && rm "dist/site/$f.bak"
  grep -q "pulso-bravio-${VERSAO}" "dist/site/$f"
done
touch dist/site/.nojekyll
(cd dist/site && zip -qr -X ../pulso-bravio-web.zip . -x '.nojekyll')
echo "dist/site pronto e dist/pulso-bravio-web.zip ($(du -h dist/pulso-bravio-web.zip | cut -f1)), versão ${VERSAO}"
