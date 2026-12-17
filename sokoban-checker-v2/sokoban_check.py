#!/usr/bin/env python3
"""箱押しパズルの解の有無と最小押し回数を検査する。

Usage: python3 sokoban_check.py [--max-states N] LEVEL.txt
       cat LEVEL.txt | python3 sokoban_check.py -

終了コード: 0 SOLVABLE / 1 UNSOLVABLE / 2 UNKNOWN / 3 INVALID
"""
import argparse
import sys
from collections import deque

MAX_STATES = 2_000_000
DIRS = ((0, -1), (0, 1), (-1, 0), (1, 0))


def parse(text):
    """明示的に記述された床だけを有限の盤面とする。"""
    floor, goals, boxes = set(), set(), set()
    players = []
    for y, row in enumerate(text.splitlines()):
        for x, ch in enumerate(row):
            p = (x, y)
            if ch == "#":
                continue
            if ch not in " @$.*+":
                raise ValueError(f"不正な文字 {ch!r}（行 {y+1}, 列 {x+1}）")
            floor.add(p)
            if ch in ".*+":
                goals.add(p)
            if ch in "$*":
                boxes.add(p)
            if ch in "@+":
                players.append(p)
    if len(players) != 1:
        raise ValueError(f"プレイヤーは1人必要です（{len(players)} 人）")
    if not boxes:
        raise ValueError("箱がありません")
    if len(boxes) != len(goals):
        raise ValueError(f"箱 {len(boxes)} 個とゴール {len(goals)} 個の数が合いません")
    return frozenset(floor), frozenset(goals), frozenset(boxes), players[0]


def reachable(floor, boxes, start):
    """盤面内の、箱を動かさずに歩けるマスの集合。"""
    if start not in floor or start in boxes:
        raise ValueError("プレイヤーの位置が不正です")
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in DIRS:
            n = (x + dx, y + dy)
            if n in floor and n not in boxes and n not in seen:
                seen.add(n)
                q.append(n)
    return seen


def solve(floor, goals, boxes, player, max_states=MAX_STATES):
    """押し単位のBFS。探索を打ち切ったときは UNKNOWN とする。"""
    if max_states < 1:
        raise ValueError("max_states は1以上の整数が必要です")
    if boxes <= goals:
        return "SOLVABLE", 0, 1
    start_region = reachable(floor, boxes, player)
    seen = {(boxes, min(start_region))}
    q = deque([(boxes, player, 0)])
    while q:
        cur_boxes, cur_player, pushes = q.popleft()
        region = reachable(floor, cur_boxes, cur_player)
        for bx, by in sorted(cur_boxes):
            for dx, dy in DIRS:
                stand = (bx - dx, by - dy)
                dest = (bx + dx, by + dy)
                if stand not in region:
                    continue
                if dest not in floor or dest in cur_boxes:
                    continue
                new_boxes = frozenset((cur_boxes - {(bx, by)}) | {dest})
                if new_boxes <= goals:
                    return "SOLVABLE", pushes + 1, len(seen)
                new_region = reachable(floor, new_boxes, (bx, by))
                state = (new_boxes, min(new_region))
                if state not in seen:
                    if len(seen) >= max_states:
                        return "UNKNOWN", None, len(seen)
                    seen.add(state)
                    q.append((new_boxes, (bx, by), pushes + 1))
    return "UNSOLVABLE", None, len(seen)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(3, f"INVALID: {message}\n")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("level", help="ステージファイル（- は標準入力）")
    parser.add_argument("--max-states", type=int, default=MAX_STATES,
                        help="非終端の探索状態の上限（既定: 2000000）")
    args = parser.parse_args(argv)
    if args.max_states < 1:
        parser.error("--max-states は1以上が必要です")
    try:
        if args.level == "-":
            text = sys.stdin.read()
        else:
            with open(args.level, encoding="utf-8") as f:
                text = f.read()
        verdict, pushes, states = solve(*parse(text), max_states=args.max_states)
    except (ValueError, OSError) as e:
        print(f"INVALID: {e}", file=sys.stderr)
        return 3

    if verdict == "SOLVABLE":
        print(f"SOLVABLE: 最小 {pushes} 回の押しでクリアできます（登録探索状態 {states}）")
        return 0
    if verdict == "UNSOLVABLE":
        print(f"UNSOLVABLE: 探索し尽くして解がありません（登録探索状態 {states}）")
        return 1
    print(f"UNKNOWN: 状態数上限 {args.max_states} に達しました（登録探索状態 {states}）。解なしとは言えません")
    return 2


if __name__ == "__main__":
    sys.exit(main())
