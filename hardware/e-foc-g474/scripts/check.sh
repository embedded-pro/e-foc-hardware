#!/bin/bash
# Every scripted check of this board's schematic and placement. CI and people run the same script.
#
#   scripts/check.sh [firmware checkout]
#
# Needs kicad-cli 10 and Python 3. The schematic is rebuilt first; the last check fails if that changed a tracked file.
set -uo pipefail
cd "$(dirname "$0")/.."
name=$(basename "$PWD")
skills=$(cd ../../.claude/skills && pwd)
firmware=${1:-}
tmp=$(mktemp -d)
trap 'rm -rf "${tmp:?}"' EXIT

# KiCad's own library tables: a machine that never opened KiCad has none, and ERC then warns for every symbol.
share=${KICAD_SHARE:-/usr/share/kicad}
mkdir -p "$tmp/config/10.0" "$tmp/log"
cp "$share"/template/{sym,fp}-lib-table "$tmp/config/10.0/"
export KICAD_CONFIG_HOME="$tmp/config" KICAD10_SYMBOL_DIR="$share/symbols" KICAD10_FOOTPRINT_DIR="$share/footprints"

status=0
report() {   # report <name> <exit code>
    if [ "$2" -eq 0 ]; then echo "PASS  $1"; else echo "FAIL  $1"; status=1; fi
    sed 's/^/      /' "$tmp/log/$1"
}
declare -A pids
start() {    # start <name> <command...>: in the background, output to a log
    local id=$1; shift
    "$@" >"$tmp/log/$id" 2>&1 &
    pids[$id]=$!
}
footprints() {   # every symbol against its footprint, on a throw-away board made from the schematic
    mkdir "$tmp/board" && cp -r ./*.kicad_sch ./*.kicad_pro ./*.kicad_sym ./*.pretty ./*-lib-table "$tmp/board/" &&
    python3 "$skills/pcb-placement/scripts/sync.py" "$tmp/board/$name.kicad_pcb" --layers 2 | tail -1 &&
    python3 "$skills/schematic-capture/scripts/library_check.py" "$tmp/board/$name.kicad_pcb" | tail -1
}

before=$(git status --porcelain -- .; git diff -- . | sha256sum)
python3 "$skills/schematic-capture/scripts/schgen.py" build scripts/schgen/config.py >"$tmp/log/build" 2>&1
report build $?
python3 "$skills/pcb-copper/scripts/netclasses.py" assign "$name.kicad_pro" >"$tmp/log/netclasses" 2>&1
report netclasses $?

start library python3 scripts/make_library.py --check
start net-rules python3 scripts/net_rules.py --check
start netlist python3 "$skills/schematic-capture/scripts/schgen.py" check scripts/schgen/config.py
start erc kicad-cli sch erc --severity-all --exit-code-violations -o "$tmp/erc.rpt" "$name.kicad_sch"
start pinmap python3 scripts/check_pinmap.py --schematic ${firmware:+--firmware "$firmware"}
start footprints footprints
start sizing python3 simulation/sizing.py --check
start board python3 "$skills/pcb-placement/scripts/sync.py" "$name.kicad_pcb" --check
start title-block python3 scripts/title_block.py check
start pin-labels python3 scripts/pin_labels.py check
start bar-drawing python3 scripts/bar_drawing.py --check
start loop python3 simulation/loop.py --check
start copper-drop python3 simulation/copper_drop.py --check
start trace python3 "$skills/hardware-project/scripts/trace.py" --root . ${firmware:+--firmware "$firmware"}
for id in library net-rules netlist erc pinmap footprints sizing board title-block pin-labels bar-drawing loop copper-drop trace; do
    wait "${pids[$id]}"
    report "$id" $?
done
[ -s "$tmp/erc.rpt" ] && grep -A4 '^\[' "$tmp/erc.rpt"

after=$(git status --porcelain -- .; git diff -- . | sha256sum)
: >"$tmp/log/up-to-date"
[ "$before" = "$after" ]
report up-to-date $?
exit $status
