"""Solver for the BATTLE 'you win' test: place my ships where they start (five spaces),
read the computer's sea from the game's memory, and fire at its ship cells row by row,
then at water for as many extra shots as needed until the computer sinks one of my ships
before the last of its own goes. usage: solve_BATTLE.py"""
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))                      # testing/
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))  # the repository
import test_games as T

PATH = os.path.join(ROOT, 'games/BATTLE.B8S')
START = b'\0x     '


def cellname(c):
    return ('abcdefghij'[c % 12 - 1] + str(c // 12 - 1)).encode()


def solve():
    r, out = T.play(PATH, START)
    v = r.r(r.let + 2 * (ord('v') - 0x41))
    sea = [r.m[v + i] for i in range(144)]
    ships = [c for c in range(144) if 1 <= sea[c] <= 5]
    ships.sort(key=lambda c: (c // 12, c % 12))
    print(len(ships), 'ship cells:', b' '.join(cellname(c) for c in ships).decode())
    return START + b''.join(cellname(c) for c in ships) + b'n'


if __name__ == '__main__':
    keys = solve()
    print(keys)
    r, out = T.play(PATH, keys)
    print(r.error, re.findall(rb'(?:You fire at [A-J]\d|You sank my \w+|I sank your \w+|You sank my whole[^!]*!\S*|I sank your whole[^!]*!)[^.\x1b]*', out))
