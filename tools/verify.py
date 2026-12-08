"""Verify the anonymized fit and the reference colour transform. Standard library only."""
import csv
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def solve(a, b):
    """Solve a small dense system with partial pivoting."""
    m = [list(row) + [v] for row, v in zip(a, b)]
    for j in range(len(m)):
        k = max(range(j, len(m)), key=lambda i: abs(m[i][j]))
        m[j], m[k] = m[k], m[j]
        divisor = m[j][j]
        if abs(divisor) < 1e-14:
            raise ValueError("singular system")
        m[j] = [v / divisor for v in m[j]]
        for i, row in enumerate(m):
            if i != j:
                m[i] = [v - row[j] * w for v, w in zip(row, m[j])]
    return [row[-1] for row in m]


def rgb_to_xyz(primaries):
    columns = [(x / y, 1, (1-x-y) / y) for x, y in primaries]
    rows = list(zip(*columns))
    white_x, white_y = 0.3127, 0.3290
    scales = solve(rows, [white_x/white_y, 1, (1-white_x-white_y)/white_y])
    return [[v*s for v, s in zip(row, scales)] for row in rows]


def encode(x):
    if x <= 0.010591:
        return 5.367655*x + 0.092809
    return 0.247190*math.log10(5.555556*x + 0.052272) + 0.385537


def norm(v):
    return math.sqrt(sum(x*x for x in v))


def relative_error(values, targets):
    return norm([v-t for v, t in zip(values, targets)]) / norm(targets)


def close(value, expected, tol):
    if not math.isclose(value, expected, abs_tol=tol, rel_tol=0):
        raise ValueError(f"expected {expected} within {tol}, got {value}")


def main():
    vg = rgb_to_xyz([(0.730,0.280), (0.165,0.840), (0.100,-0.030)])
    awg = rgb_to_xyz([(0.684,0.313), (0.221,0.848), (0.0861,-0.1020)])
    matrix = list(zip(*(solve(awg, column) for column in zip(*vg))))
    print("Linear V-Gamut to AWG3 (column-vector convention)")
    for row in matrix:
        print(" ".join(f"{x: .8f}" for x in row))
        close(sum(row), 1, 1e-10)
    for rgb, expected in [((.18,.18,.18),0), ((.60,.05,.03),-94.47), ((.04,.06,.55),40.10)]:
        target = [sum(v*x for v,x in zip(row,rgb)) for row in matrix]
        dy = 1023 * sum(w*(encode(y)-encode(x)) for w,x,y in zip((.2126,.7152,.0722),rgb,target))
        close(dy, expected, 0.01)
        print(f"Reference {rgb}: delta Y' = {dy:.3f} codes")

    data = json.loads((DATA / "limat-fit.json").read_text())
    target = [matrix[i][j] - float(i == j) for i in range(3) for j in (1,2)]
    slopes = []
    for col in zip(*data["xty"]):
        slopes.extend(solve(data["xtx"], col)[1:])
    error = relative_error(slopes, target)
    close(error, 2.5743, 0.001)
    print(f"Fit I: relative coefficient error {error:.4f}")
    for name in ("repeat_ss", "response_ss"):
        print(name, [round(math.sqrt(v / data["blocks"]), 4) for v in data[name]])
    with (DATA / "limat-paired-fields.csv").open() as stream:
        pairs = list(csv.DictReader(stream))
    # Compare the primary series. Keep the second session as a repeatability check.
    terms = ("r_gr", "r_br", "g_gr", "g_br", "b_gr", "b_br")
    primary = {r["field_hex"]: r for r in pairs if r["session"] != "2"}
    repeats = [r for r in pairs if r["session"] == "2"]
    for row in repeats:
        difference = max(abs(float(row[t]) - float(primary[row["field_hex"]][t])) for t in terms)
        print(f"Repeat {row['field_hex']}: largest per-unit slope change {difference:.7f}")
    fields = ("0x04", "0x08", "0x0A", "0x0E", "0x16", "0x18")
    model = [[float(primary[field][term]) for field in fields] for term in terms]
    proposal = [round(v) for v in solve(model, target)]
    if proposal != [6, 9, 9, -27, -1, -2]:
        raise ValueError(f"unexpected first combination: {proposal}")
    print(f"Full-span fit predicts {proposal}; Fit I measures its actual response.")
    with (DATA / "working-point.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    error = relative_error([float(r["measured"]) for r in rows], [float(r["target"]) for r in rows])
    close(error, 2.145, 0.003)
    print(f"Fit II (rounded inputs): relative coefficient error {error:.3f}")


if __name__ == "__main__":
    main()
