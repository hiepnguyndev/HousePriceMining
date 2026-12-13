"""Chạy toàn bộ khai phá: python mining/run_all.py  -> kết quả trong mining/output/"""
import runpy
from pathlib import Path

for step in ["phan_lop", "hoi_quy", "phan_cum", "luat_ket_hop"]:
    print(f"\n{'=' * 20} {step} {'=' * 20}")
    runpy.run_path(str(Path(__file__).parent / f"{step}.py"), run_name="__main__")
