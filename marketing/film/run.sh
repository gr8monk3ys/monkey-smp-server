#!/bin/bash
# Boots the packaged server and a client, and films. Runs in CI (.github/workflows/film.yml).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
out="$repo/film-out"; mkdir -p "$out"
exec > >(tee "$out/run.log") 2>&1

(cd "$here/mod" && gradle --no-daemon classes > "$out/gradle.log" 2>&1) & gradle=$!

cd "$repo" && python3 tools/build.py
unzip -q dist/MonkeySMP-Server-*.zip -d /tmp/monkey
root=/tmp/monkey/MonkeySMP-Server
"$root/monkey/monkey.sh" install -AcceptEula -NonInteractive -NoOwner > "$out/install.log" 2>&1
wait $gradle || { tail -50 "$out/gradle.log"; exit 1; }

# The film copy: offline names for the stand-in players, and none of the jobs that only cost the runner time.
server="$root/server"
rm -f "$server"/plugins/grimac-*.jar "$server"/plugins/bluemap-*.jar "$server"/plugins/tebex-*.jar
sed -i -e 's/^online-mode=.*/online-mode=false/' -e 's/^enable-code-of-conduct=.*/enable-code-of-conduct=false/' \
  -e 's/^view-distance=.*/view-distance=14/' -e 's/^difficulty=.*/difficulty=peaceful/' \
  -e 's/^broadcast-rcon-to-ops=.*/broadcast-rcon-to-ops=false/' "$server/server.properties"
sed -i '/^antiAlt:/,/^[a-z]/s/enabled: true/enabled: false/' "$server/plugins/LifeStealZ/config.yml"
(cd "$here" && npm install --no-save --no-audit --no-fund mineflayer@4.39.1 > "$out/npm.log" 2>&1)
mkdir -p "$here/mod/run"
cp "$here/options.txt" "$here/mod/run/options.txt"
python3 -m pip install --quiet --break-system-packages pillow
python3 "$here/skins.py" "$here/mod/run/resourcepacks/stand-ins"

java=$(find "$root" -type f -name java -perm -u+x | head -1)
(cd "$server" && "$java" -Xms4G -Xmx5G -XX:+UseG1GC -jar paper.jar --nogui < <(sleep infinity) > "$out/server.log" 2>&1) &
for _ in $(seq 150); do grep -q 'Done (' "$server/logs/latest.log" 2>/dev/null && break; sleep 2; done
grep 'Done (' "$server/logs/latest.log" || { tail -60 "$out/server.log"; exit 1; }

(cd "$here/mod" && xvfb-run -a -s "-screen 0 1920x1080x24" gradle --no-daemon runClient \
  --args="--username ${FILM_NAME:-Kiko} --width 1920 --height 1080 --quickPlayMultiplayer 127.0.0.1:25565" > "$out/client.log" 2>&1) &

filmed=0
python3 "$here/shots.py" "$server" "$out" || filmed=$?
cp "$server/logs/latest.log" "$out/server-latest.log"
ls -la "$out"
kill $(jobs -p) 2>/dev/null || true
pkill java || true
exit $filmed
