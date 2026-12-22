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

jar=$(find ~/.gradle/caches/fabric-loom "$here/mod/.gradle" -name '*minecraft*26.2*.jar' | grep -v -i source | head -20)
echo "$jar"
main=$(echo "$jar" | xargs ls -S | head -1)
for c in net.minecraft.client.Camera net.minecraft.client.renderer.GameRenderer net.minecraft.client.DeltaTracker \
  'net.minecraft.client.DeltaTracker$Timer' net.minecraft.client.Minecraft net.minecraft.client.Screenshot \
  net.minecraft.client.Options com.mojang.blaze3d.pipeline.RenderTarget com.mojang.blaze3d.platform.Window \
  net.minecraft.client.gui.Gui net.minecraft.client.gui.Hud net.minecraft.client.KeyMapping \
  net.minecraft.client.multiplayer.ClientPacketListener net.minecraft.client.player.LocalPlayer \
  net.minecraft.client.gui.screens.inventory.AbstractContainerScreen net.minecraft.client.multiplayer.MultiPlayerGameMode \
  net.minecraft.client.renderer.LevelRenderer com.mojang.blaze3d.platform.NativeImage; do
  echo "=== $c"; javap -p -cp "$main" "$c" || true
done > "$out/javap.txt"
ls -la "$root/server" "$root/server/plugins" || true
