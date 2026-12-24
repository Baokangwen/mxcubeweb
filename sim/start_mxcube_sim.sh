#!/bin/bash
# Isolated MXCuBE simulation instance on port 8082.
# Managed in yulong branch: sim/config mirrors BL19U1 object roles with mockups.
# Does not modify or restart the live service on port 8081.
SIM_DIR=/home/mxcube19u1/mxcube/mxcube3/sim/config
export MXCUBE_PORT=8082
export PYTHONPATH=$SIM_DIR:$PYTHONPATH
cd /home/mxcube19u1/mxcube/mxcube3
exec /home/mxcube19u1/anaconda3/envs/mxcubeweb/bin/python -u mxcube3-server \
  -p 8082 \
  -l /home/mxcube19u1/logs/mxcube_sim.log \
  -r "$SIM_DIR:/home/mxcube19u1/mxcube/mxcubecore/mxcubecore/configuration:/home/mxcube19u1/mxcube/mxcubecore/mxcubecore/configuration/mockup:/home/mxcube19u1/mxcube/mxcubecore/mxcubecore/configuration/mockup/web" \
  --static-folder /home/mxcube19u1/mxcube/mxcube3/ui/build
