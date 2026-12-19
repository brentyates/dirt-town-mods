#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
sdk=${DIRT_TOWN_MAC_SDK:?Set DIRT_TOWN_MAC_SDK to the local Mac loader SDK}
out=${1:-build/playtest}
mkdir -p "$out"
clang++ -std=c++17 -O2 -fobjc-arc -fvisibility=hidden -Wall -Wextra -Werror \
  -I"$sdk/include" -I"$sdk/third_party/imgui" -dynamiclib -undefined dynamic_lookup \
  -framework AppKit native/playtest.mm -o "$out/prairie_playtest.dylib"
swiftc -module-cache-path "$out/swift-cache" -parse-as-library -O -warnings-as-errors playtest/capture.swift -o "$out/capture"
clang++ -std=c++17 -O2 -fobjc-arc -Wall -Wextra -Werror \
  -I"$sdk/include" -I"$sdk/third_party/imgui" -dynamiclib -undefined dynamic_lookup \
  -framework AppKit playtest/controls.mm -o "$out/controls.dylib"
