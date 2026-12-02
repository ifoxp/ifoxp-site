#!/bin/bash
# Watches a render on the PC every 2 minutes and EXITS (so the session wakes up) as soon as something is off:
#   an error in the log, Blender gone (finished or crashed), no new saved frame for STALL minutes, the GPU idle.
# Every check prints one status line. The owner's rule (2026-11-30): never wait 70 minutes on a hung render.
#   spikes/north/pc/renderwatch.sh <log on the PC, relative to /mnt/g/Claude/ff> [STALL minutes, default 10]
# Render with PROFILE=1 (light.py): its "Sample n/N" lines since the last "Read blend" tell the watch that Cycles started in
# the current Blender (the idle-GPU check waits for them; a log of several Blender runs in a row starts over each time).
LOG=$1; STALL=${2:-10}; EVERY=${EVERY:-120}; IDLE=0
while true; do
  R=$(ssh pc-render "cd /mnt/g/Claude/ff; \
    B=\$(/mnt/c/Windows/System32/tasklist.exe | grep -ci blender); \
    E=\$(grep -caE 'Traceback|out of GPU|Error: |EXCEPTION' $LOG 2>/dev/null); \
    S=\$(grep -ca 'Saved:' $LOG 2>/dev/null); \
    A=\$(( \$(date +%s) - \$(stat -c %Y $LOG 2>/dev/null || date +%s) )); \
    L=\$(grep -a 'Saved:' $LOG 2>/dev/null | tail -1 | grep -o \"[^\\\\\\\\]*'\$\" | tr -d \"'\"); \
    P=\$(tac $LOG 2>/dev/null | sed '/Read blend/q' | grep -caE 'Sample [0-9]+/'); \
    G=\$(/usr/lib/wsl/lib/nvidia-smi --query-gpu=utilization.gpu,memory.used,power.draw --format=csv,noheader,nounits | tr -d ' '); \
    echo \"\$B|\$E|\$S|\$A|\$L|\$G|\$P\"")
  IFS='|' read -r B E S A L G P <<< "$R"; U=${G%%,*}
  [ -z "$SAVED0" ] && SAVED0=$S && T0=$(date +%s)
  [ "$S" != "$SAVED0" ] && SAVED0=$S && T0=$(date +%s)
  QUIET=$(( ($(date +%s) - T0) / 60 ))
  echo "$(date +%T) blender=$B saved=$S (last: ${L:-none}, ${QUIET} min ago) errors=$E gpu(util,MiB,W)=$G"
  [ "${E:-0}" -gt 0 ] && { echo "RENDERWATCH: errors in $LOG"; ssh pc-render "grep -E 'Traceback|out of GPU|Error: ' -A3 /mnt/g/Claude/ff/$LOG | head -12"; exit 1; }
  [ "${B:-0}" -eq 0 ] && { echo "RENDERWATCH: Blender is gone (finished or crashed), $S frames saved"; exit 0; }
  [ "${P:-0}" -gt 0 ] && [ "${A:-0}" -ge "${HANG:-240}" ] && { echo "RENDERWATCH: Cycles started but the log has not moved for ${A} s - stuck on a sample"; exit 4; }   # k630 sat on "Sample 0/16" for 12 min at 100% GPU
  [ "$QUIET" -ge "$STALL" ] && { echo "RENDERWATCH: no new frame for $QUIET min - hung or far too slow"; exit 2; }
  if [ "${P:-0}" -gt 0 ] && [ "${U:-0}" -lt 20 ]; then IDLE=$((IDLE + 1)); else IDLE=0; fi   # only once Cycles samples: scene setup and scatter run on the CPU
  [ "$IDLE" -ge 3 ] && { echo "RENDERWATCH: GPU idle for 3 checks while Blender runs"; exit 3; }
  sleep "$EVERY"
done
