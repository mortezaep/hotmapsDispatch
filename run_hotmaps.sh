#!/bin/bash
cd /Users/morteza/Desktop/hotmapsDispatch
source $(conda info --base)/etc/profile.d/conda.sh
conda activate hotmapsdispatch
python -m app --solver gurobi --openbrowser True --port -1
echo 'Press Enter to continue...'
read
