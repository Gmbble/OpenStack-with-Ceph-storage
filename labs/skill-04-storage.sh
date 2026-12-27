#!/usr/bin/env bash
# Skill 4: storage and backup. Read-only, except the optional fio test,
# which writes one temporary file. Start it with: RUN_FIO=1 FIO_SIZE=8G FIO_TIME=300 ./skill-04-storage.sh
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

fio_test() {
  local dir="${FIO_DIR:-/var/tmp}" size="${FIO_SIZE:-8G}" time="${FIO_TIME:-300}" file direct out
  file="$dir/lab-fio.tmp"
  for direct in 1 0; do
    out="$(fio --name=lab --filename="$file" --size="$size" --rw=randread --bs=4k \
        --iodepth=32 --numjobs=4 --direct="$direct" --runtime="$time" --time_based --group_reporting 2>&1 \
      | grep -E 'IOPS|clat percentiles|99\.00th|99\.90th')" || true
    [ -n "$out" ] && emit "fio 4k random read, size=$size, ${time}s, direct=$direct" "$out"
  done
  rm -f "$file"
}

body() {
  run lsblk -f
  run df -hT
  run df -i
  priv pvs
  priv vgs
  priv lvs
  shell "grep -E '^md|blocks' /proc/mdstat"
  run iostat -x 5 12
  if [ "${RUN_FIO:-0}" = "1" ]; then
    if have fio; then fio_test; else note "missing tool: fio"; fi
  fi
}
report skill-04-storage
