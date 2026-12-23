#!/bin/bash

mkdir -p ~/logs

npm_process_id=$(pidof npm)
redis_process_id=$(pgrep -x redis-server)
mx3_process_id=$(pgrep -f "mxcube3-server")

# 如果 /opt/bl17b_mxcube 存在再启动 npm（如果你是用 --static-folder 的 ui/build，其实不需要这段）
if [[ -d /opt/bl17b_mxcube ]]; then
   if [[ -z "$npm_process_id" ]]; then
      echo "starting npm..."
      (cd /opt/bl17b_mxcube && nohup npm start > ~/logs/npm.log 2>&1 &)
   else
      echo "npm already running"
   fi
fi

if [[ -z "$redis_process_id" ]]; then
   echo "starting redis-server..."
   nohup redis-server > ~/logs/redis_server.log 2>&1 &
else
   echo "redis already running"
fi

if [[ -n "$mx3_process_id" ]]; then
   echo "mxcube already running (PID: $mx3_process_id) !"
   exit 0
fi

echo "starting Mxcube..."
source /home/mxcube19u1/anaconda3/etc/profile.d/conda.sh
conda activate mxcubeweb

# Ctrl+C 时彻底停掉 mxcube3-server 及视频流子进程
cleanup() {
   echo ""
   echo "Stopping MXCuBE and video streamer..."
   if [[ -n "$MX3_PID" ]]; then
      kill -TERM "$MX3_PID" 2>/dev/null
      sleep 1
      kill -KILL "$MX3_PID" 2>/dev/null
   fi
   pkill -f "streaming_processes.py" 2>/dev/null
   pkill -f "websocket-relay.js" 2>/dev/null
   exit 0
}
trap cleanup INT TERM

# -u 保证终端实时看到日志，同时 -l 写入 ~/logs/mxcube.log
python3 -u /home/mxcube19u1/mxcube/mxcube3/mxcube3-server \
   -l ~/logs/mxcube.log \
   -r /home/mxcube19u1/mxcube/mxcubecore/mxcubecore/configuration \
   --static-folder /home/mxcube19u1/mxcube/mxcube3/ui/build &
MX3_PID=$!

wait "$MX3_PID"