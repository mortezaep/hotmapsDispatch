@echo off
cd /d C:\Mac\Home\Desktop\hotmapsDispatch
call conda activate hotmapsdispatch
python -m app --solver gurobi --openbrowser True --port -1
pause
