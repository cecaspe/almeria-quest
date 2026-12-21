#!/bin/bash
# Actualiza los datos del tiempo de Almería Quest. Uso: AQ_APP=/ruta/salida bash actualizar.sh
D="$(cd "$(dirname "$0")" && pwd)"; export AQ_APP="${AQ_APP:-$D/../app}"; mkdir -p "$AQ_APP/meteo"
python3 -c "import cfgrib,xarray" 2>/dev/null || pip install -q eccodes cfgrib xarray >/dev/null 2>&1 || echo "aviso: sin cfgrib (no habrá oleaje)"
ok=0
python3 "$D/build_meteo.py" niscalos-bacares 37.2356336 -2.4182022 1755 && ok=$((ok+1))
python3 "$D/build_meteo.py" ai-alfahuara 37.7053597 -2.2419645 1150 && ok=$((ok+1))
python3 "$D/build_meteo.py" ai-la-muela 37.7147584 -2.037355 1250 && ok=$((ok+1))
python3 "$D/build_tiempo.py" && ok=$((ok+1))
echo "Hecho: $ok de 4 ficheros. Salida en $AQ_APP:"; ls -la "$AQ_APP" "$AQ_APP/meteo"
