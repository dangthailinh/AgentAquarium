"""Rebuild the native Drawquarium AgentAquarium package from the pinned stock BP_Fish."""
import argparse
from pathlib import Path

from aquarium import ROOT
from build_slow_swim import build
from ecofish import patch


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'AgentAquarium')
    args = parser.parse_args()
    build(patch, args.out.resolve(), 'AgentAquarium', 'Drawquarium - AgentAquarium')
