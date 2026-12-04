#!/usr/bin/env bash
# Instala o CuidaMais UCC numa org Developer Edition ou Trailhead Playground.
# Uso:  bash scripts/deploy.sh <alias-da-org>
# Pré-requisito: sf org login web --alias <alias>
set -euo pipefail
ALIAS="${1:?Indique o alias da org (ex.: cuidamais)}"
cd "$(dirname "$0")/.."

DASH="force-app/main/default/dashboards/CuidaMais_Dashboards/CuidaMais_Visao_Direcao.dashboard-meta.xml"
export SF_RUNNING_USER
SF_RUNNING_USER="$(sf org display --target-org "$ALIAS" --json | python3 -c "import json,sys; print(json.load(sys.stdin)['result']['username'])")"

restore_placeholder() {
  python3 -c "
import os, pathlib
p = pathlib.Path('$DASH')
u = os.environ.get('SF_RUNNING_USER', '')
if u:
    p.write_text(p.read_text(encoding='utf-8').replace(u, 'user@example.com'), encoding='utf-8')
"
}
trap restore_placeholder EXIT

python3 -c "
import os, pathlib
p = pathlib.Path('$DASH')
p.write_text(p.read_text(encoding='utf-8').replace('user@example.com', os.environ['SF_RUNNING_USER']), encoding='utf-8')
"

sf project deploy start --manifest manifest/package.xml --target-org "$ALIAS" --wait 30
sf org assign permset --name CuidaMais_Equipa_Clinica --target-org "$ALIAS"
sf data import tree --plan data/tree/plano-importacao.json --target-org "$ALIAS"
echo "Instalação concluída. Abra o dashboard «CuidaMais — Visão da Direção» e clique em Atualizar."
