"""Retrain the ML baseline.  Usage:  python scripts/train_model.py [--csv data.csv]
CSV columns: text,label   (label: 1 = scam-like, 0 = ordinary)"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import ml  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--csv")
args = ap.parse_args()
_, n, src = ml.train(args.csv)
print(f"Trained on {n} examples from {src}. Saved to backend/models/")
