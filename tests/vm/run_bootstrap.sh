#!/bin/bash
# Runs Rattle's bootstrap with /usr/bin/time -v, and samples memory every 30 s.
source ~/.cargo/env
cd ~/src/rattle-repo/rattle
( while true; do echo "$(date -u +%FT%TZ) $(free -b | awk '/Mem:/{print $3}')" >> ~/mem.log; sleep 30; done ) &
SAMPLER=$!
date -u +%FT%TZ > ~/bootstrap.start
/usr/bin/time -v -o ~/bootstrap.time ./bootstrap.sh > ~/bootstrap.log 2>&1
echo $? > ~/bootstrap.exit
date -u +%FT%TZ > ~/bootstrap.end
kill $SAMPLER
