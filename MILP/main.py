# 本地实验参数：改这里即可。可用案例 Small_01 ... Large_03。
CASES = ["Large_03"]
STRATEGIES = ['Default', 'P1', 'P2']
CAPACITIES = [2]  # 可选 [1, 2, 3]
INPUT_DIR = "Cases"
OUTPUT_DIR = "Results"
SETTINGS = dict(
    solver_limit=1800, threads=1, seed=2025, gap=0.0,
    progress_interval_seconds=5,  # 常规进度记录的最小间隔（秒）
    integrality_tolerance=1e-8, log_level=2,
    planning_horizon=10080, turnaround_time=35,
    maintenance_duration=480, max_ground_time=1440,
)

from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"shared"))
from experiment import launch
from integrated import exact

if __name__=="__main__":
    launch("MILP",exact,CASES,STRATEGIES,CAPACITIES,SETTINGS,INPUT_DIR,OUTPUT_DIR)
