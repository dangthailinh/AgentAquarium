"""Fictional life histories. Days are compressed aquarium days, size is UE actor scale."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Fish:
    name: str
    food: str
    price: int
    scale: float
    height: float
    optimum: float
    tolerance: float
    oxygen: float
    mature: float
    growth: float
    interval: float
    incubation: float
    life: float


FISH = [
    Fish('Pout', 'algae', 24, .245, 265, 25, 5, 4.5, 14, .105, 13, 2, 104),
    Fish('Salted Egg', 'plankton', 20, .215, 326, 27, 4, 4.1, 11, .135, 10, 1.5, 89),
    Fish('Flip Flop', 'plankton', 23, .265, 214, 24, 4, 5.0, 18, .092, 16, 3, 123),
    Fish('Whiskers', 'detritus', 32, .295, 118, 26, 6, 3.6, 27, .065, 24, 5, 183),
    Fish('Narrowleaf', 'plants', 26, .243, 188, 23, 4, 4.6, 20, .078, 17, 3.5, 144),
    Fish('Bubble', 'plankton', 18, .192, 352, 27, 4, 3.5, 9, .165, 9, 1, 80),
    Fish('Baguette', 'detritus', 30, .28, 157, 25, 5, 4.2, 24, .07, 21, 4, 162),
    Fish('Milk Tooth', 'fry', 44, .32, 240, 26, 4, 5.1, 32, .055, 27, 6, 205),
    Fish('Lantern', 'ambush', 52, .37, 105, 24, 5, 4.7, 38, .048, 34, 7, 226),
    Fish('Wide Lip', 'suction', 48, .35, 216, 26, 5, 4.4, 29, .061, 30, 5, 174),
    Fish('Dart', 'dash', 56, .39, 313, 25, 4, 5.3, 34, .059, 32, 6, 192),
]

# One-character keys keep the same GVAS record size and generation offset.
# NGO9 is reserved for the three pieces of habitat in the original tank.
CHASE, AMBUSH, SUCTION, DASH = range(8, 12)
KEYS = '12345678ABC'
assert len(KEYS) == len(FISH)


def prefix(kind):
    return 'NGO' + KEYS[kind-1]


def artwork(kind):
    return kind if kind <= CHASE else kind + 3
