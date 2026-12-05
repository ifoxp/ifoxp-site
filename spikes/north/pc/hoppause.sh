#!/bin/bash
# Pauses the final hops or the final flight (runs ON the PC): the batch script and its Blender go, ComfyUI and the rest stay. hopfinal.sh / flightfinal.sh again resumes.
pkill -f "[h]opfinal.sh"; pkill -f "[f]lightfinal.sh"; pkill -f "[h]opdraft.sh"; /mnt/c/Windows/System32/taskkill.exe /F /IM blender.exe > /dev/null 2>&1
echo "HOPFINAL paused $(date +%H:%M)" | tee -a /mnt/g/Claude/ff/out/site/hops.log
