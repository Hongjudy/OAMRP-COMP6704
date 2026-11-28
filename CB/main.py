# L 的 VI-3/5 均无有效行，默认仅配对运行新旧交付逻辑。
# 需要完整 2×2 时，再加 Enhanced_ALL 和 Enhanced_ALL_Early。
CASES = ["Large_01", "Large_02", "Large_03"]
STRATEGIES = ["Enhanced_VI4", "Enhanced_VI4_Early"]
CAPACITIES = [2]
INPUT_DIR = "Cases"
OUTPUT_DIR = "Results_Graded"
SETTINGS = dict(
    mp_first_seconds=300, sp_reserve_seconds=60, solver_limit=1800, threads=1, seed=19, gap=0.0,
    integrality_tolerance=1e-8, log_level=2,
    planning_horizon=10080, turnaround_time=35,
    maintenance_duration=480, max_ground_time=1440,
)

from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"shared"))
from experiment import launch
from benders import benders

if __name__=="__main__":
    launch("CB",benders,CASES,STRATEGIES,CAPACITIES,SETTINGS,INPUT_DIR,OUTPUT_DIR)
