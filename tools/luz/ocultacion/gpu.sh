#!/usr/bin/env bash
# Ensayo OpenGLCore en el Editor Linux abierto. Todo el código de medida vive fuera de Assets.
source "$(dirname "$0")/../lib.sh"
source "$LUZ_DIR/ocultacion/vista.sh"
carpeta=$(mktemp -d) || exit 1
fuentes="$LUZ_DIR/ocultacion"
destino="$ALBUM/etapa2-ocultacion"
mkdir -p "$destino" || exit 1
cc -O2 -std=c11 -fPIC -shared "$fuentes/reloj-gl.c" -o "$carpeta/libreloj.so" -lGL || exit 1
sed "s#RUTA_NATIVA#$carpeta/libreloj.so#" "$fuentes/MedidorGpu.cs" > "$carpeta/MedidorGpu.cs" || exit 1
EXTRA_CS="$carpeta/MedidorGpu.cs" bash "$RAIZ/tools/region/compila.sh" "medidor-$$" || exit 1
(
  cd "$PROYECTO" || exit 1
  python - "$carpeta" <<'PY'
from pathlib import Path
import sys
base = Path(sys.argv[1])
rsp = next(Path('Library/Bee/artifacts').glob('*.dag/ElBosque.Editor.rsp'))
opts = [s for s in rsp.read_text().splitlines() if not s.startswith(('"Assets/', '-out:', '-refout:'))]
opts.extend([f'-out:"{base}/Medidor.dll"', f'"{base}/MedidorGpu.cs"'])
(base / 'medidor.rsp').write_text('\n'.join(opts))
PY
  version=$(awk '/m_EditorVersion:/{print $2}' ProjectSettings/ProjectVersion.txt)
  sdk="${UNITY_DATA:-$HOME/Unity/Hub/Editor/$version/Editor/Data}/DotNetSdk"
  csc=$(find "$sdk" -name csc.dll -print -quit)
  "$sdk/dotnet" "$csc" -nologo @"$carpeta/medidor.rsp"
) || exit 1
escena_region(){ echo Sandbox.unity; }
luz_pasos(){
  local m r
  evl "System.AppDomain.CurrentDomain.SetData(\"salidaOcultacion\", @\"$destino\"); return \"ok\";" 15 >/dev/null
  m=$(evf "$fuentes/malla-player.cs" 30)
  echo "$m"
  r=$(evl "var a=System.Reflection.Assembly.Load(System.IO.File.ReadAllBytes(@\"$carpeta/Medidor.dll\"));return a.GetType(\"PruebasOcultacion.MedidorGpu\").GetMethod(\"Inicia\").Invoke(null,new object[]{@\"$destino\"}).ToString();" 20)
  [[ $r == programada ]] || { echo "$r"; return 1; }
  espera_gancho 100 && [[ $m == 'malla verificada' ]] && [[ $(wc -l < "$destino/gpu-gl.tsv") -gt 1 ]]
}
while true; do
  toma sandbox /dev/null "$destino" 0 0 0 0
  codigo=$?
  [[ $codigo == 3 ]] || break
  sleep 8
done
if [[ $codigo == 0 ]]; then
  python "$fuentes/resumen-gpu.py" "$destino" || codigo=1
  if magick "$destino/composicion.png" -quality 92 "$destino/composicion.jpg"; then
    mv "$destino/composicion.png" "$carpeta/"
  else
    codigo=1
  fi
fi
rm -rf "$carpeta"
exit "$codigo"
