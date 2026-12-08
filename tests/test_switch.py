"""Check the right difficulty switch: B is the shimmer, A the steady picture.

    python3 tests/test_switch.py

In the lab kit's cycle-exact 6507, at the title, on the way down and inside
the Kittiwake, the switch is moved to A and back. The kit's variable flicker
must follow it from the next frame (0 is steady), every frame must still be
262 lines whichever picture is drawn, and the picture in the cartridge's RAM
must not depend on the switch. tests/test_steady.py checks what the steady
picture looks like on screen.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "kit", "tools"))
from labtest import Lab, report  # noqa: E402


def play(switches):
    """Play the same pushes with the switch as `switches` says at each stage."""
    lab = Lab(os.path.join(ROOT, "build", "wake-diver.bin"), os.path.join(ROOT, "build", "wake-diver.sym"))
    seen, stage = [], [0]

    def go(n, **inputs):
        for _ in range(n):
            lines = lab.run.frame(right_a=switches[stage[0]], **inputs)
            if lines != 262:
                lab.bad_frames.append((lab.n, lines))
            lab.n += 1

    for stage[0] in range(len(switches)):
        s = stage[0]
        if s == 2:                      # over the side, and skip the descent
            go(3, fire=True); go(40); go(3, fire=True); go(200)
        if s == 4:                      # a step and a turn
            go(3, stick="U"); go(60); go(3, stick="R"); go(60)
        go(120)
        seen.append((lab.z("flicker"), lab.z("desc"), lab.z("front")))
    return lab, seen


def main():
    r = []
    moved = [False, True, True, False, True, False]     # title B, title A, dive A, dive B, dive A, dive B
    lab, seen = play(moved)
    for (flick, desc, front), a, where in zip(seen, moved, ("the title", "the title", "the dive", "the dive",
                                                              "after a step and a turn", "after a step and a turn")):
        r.append((flick == (0 if a else 1), f"{where}, switch at {'A' if a else 'B'}: flicker is {flick},"
                                              f" {'steady' if a else 'the shimmer'}"))
    r.append((seen[0][1] == 0xFE and seen[2][1] == 0, f"the pushes reached the title (desc ${seen[0][1]:02X})"
                                                      f" and the dive (desc {seen[2][1]})"))
    still, _ = play([False] * len(moved))
    same = all(lab.picture(bank=b) == still.picture(bank=b) for b in range(4))
    r.append((same and bool(lab.picture(bank=lab.z("front"))), "the pictures in RAM are the same with the switch never moved"))
    lab.finish(r)
    report(r)


if __name__ == "__main__":
    main()
