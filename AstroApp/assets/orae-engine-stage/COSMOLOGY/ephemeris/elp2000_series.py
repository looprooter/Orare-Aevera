"""ELP2000-82B series evaluator — published IMCCE coefficients (VI/79)."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

ARCSEC_PER_RAD = 648000.0 / math.pi
# ELP 2000-82B nominal mean lunar distance (Chapront constants, km)
ELP_MEAN_DISTANCE_KM = 385000.5285
_SENTINEL_MEAN_DISTANCE = 99999.999

# ELP arguments W1..T..OBP — arcseconds, t = Julian centuries from J2000
_ELP_ARG_COEFFS: tuple[tuple[float, ...], ...] = (
    (785939.95571, 1732559343.73604, -5.8883, 0.006604, -0.00003169),
    (300071.67475, 14643420.2632, -38.2776, -0.045047, 0.00021301),
    (450160.39816, -6967919.3622, 6.3622, 0.007625, -0.00003586),
    (361679.22059, 129597742.2758, -0.0202, 0.000009, 0.00000015),
    (370574.42753, 1161.2283, 0.5327, -0.000138, 0.0),
)

_PLANETARY_ARG_COEFFS: tuple[tuple[float, float], ...] = (
    (908103.25986, 538101628.68898),
    (655127.28305, 210664136.43355),
    (361679.22059, 129597742.2758),
    (1279559.78866, 68905077.59284),
    (123665.34212, 10925660.42861),
    (180278.89694, 4399609.65932),
    (1130598.01841, 1542481.19393),
    (1095655.19575, 786550.32074),
)

_PRECESSION_CONSTANT = 5029.0966


@dataclass(frozen=True)
class SerieATerm:
    """IMCCE main-problem multipliers: D, l', l, F (Chapront; l'=sun, l=moon)."""

    d: int
    lp: int
    l: int
    f: int
    coeffs: tuple[float, ...]


@dataclass(frozen=True)
class SerieBTerm:
    """IMCCE serie-B multipliers: zeta, D, l', l, F."""

    zeta: int
    d: int
    lp: int
    l: int
    f: int
    phase_arcsec: float
    amplitude: float
    scale_by_mean_distance: bool = False


@dataclass(frozen=True)
class SerieCTerm:
    planet_multipliers: tuple[int, ...]
    d: int
    l: int
    f: int
    phase_arcsec: float
    amplitude: float
    scale_by_mean_distance: bool = False


@dataclass(frozen=True)
class SerieDTerm:
    planet_multipliers: tuple[int, ...]
    d: int
    lp: int
    l: int
    f: int
    phase_arcsec: float
    amplitude: float
    scale_by_mean_distance: bool = False


def _poly(coeffs: tuple[float, ...], t: float) -> float:
    acc = 0.0
    tn = 1.0
    for c in coeffs:
        acc += c * tn
        tn *= t
    return acc


def compute_elp_arguments(t: float, *, n_terms: int = 5) -> dict[str, float]:
    w1 = _poly(_ELP_ARG_COEFFS[0][:n_terms], t)
    w2 = _poly(_ELP_ARG_COEFFS[1][:n_terms], t)
    w3 = _poly(_ELP_ARG_COEFFS[2][:n_terms], t)
    te = _poly(_ELP_ARG_COEFFS[3][:n_terms], t)
    obp = _poly(_ELP_ARG_COEFFS[4][:n_terms], t)
    return {"W1": w1, "W2": w2, "W3": w3, "T": te, "OBP": obp}


def compute_delaunay_arguments(t: float, *, n_terms: int = 5) -> dict[str, float]:
    elp = compute_elp_arguments(t, n_terms=n_terms)
    return {
        "D": elp["W1"] - elp["T"] + 648000.0,
        "LP": elp["T"] - elp["OBP"],
        "L": elp["W1"] - elp["W2"],
        "F": elp["W1"] - elp["W3"],
    }


def compute_planetary_arguments(t: float) -> list[float]:
    return [c0 + c1 * t for c0, c1 in _PLANETARY_ARG_COEFFS]


def compute_precession_argument(t: float) -> float:
    w1_lin = _ELP_ARG_COEFFS[0][0] + _ELP_ARG_COEFFS[0][1] * t
    return w1_lin + _PRECESSION_CONSTANT * t


def earth_eccentricity_factors(t: float) -> tuple[float, float]:
    """Earth orbital eccentricity for solar-argument (l') terms — Meeus/ELP convention."""
    e = 1.0 - (0.002516 + 0.0000074 * t) * t
    return e, e * e


def _apply_eccentricity(amp: float, lp_mult: int, t: float) -> float:
    e, e2 = earth_eccentricity_factors(t)
    if abs(lp_mult) == 1:
        return amp * e
    if abs(lp_mult) == 2:
        return amp * e2
    return amp


def accumulated_precession_arcsec(t: float) -> float:
    """Mean precession of longitude (ELP reference → mean equinox of date)."""
    return (
        5029.0966 * t
        + 1.1120 * t * t
        + 0.000077 * t * t * t
        - 0.00002353 * t * t * t * t
    )


def _arg_rad(arcsec: float) -> float:
    return arcsec * math.pi / ARCSEC_PER_RAD


def eval_serie_a(
    delaunay: dict[str, float],
    terms: list[SerieATerm],
    t: float,
    *,
    use_cos: bool = False,
) -> float:
    acc = 0.0
    trig = math.cos if use_cos else math.sin
    for term in terms:
        arg = (
            term.d * delaunay["D"]
            + term.lp * delaunay["LP"]
            + term.l * delaunay["L"]
            + term.f * delaunay["F"]
        )
        amp = _apply_eccentricity(_poly(term.coeffs, t), term.lp, t)
        acc += amp * trig(_arg_rad(arg))
    return acc


def eval_serie_b(
    zeta: float,
    delaunay: dict[str, float],
    terms: list[SerieBTerm],
    t: float,
    *,
    distance_term: bool = False,
) -> float:
    acc = 0.0
    for term in terms:
        arg = (
            term.zeta * zeta
            + term.d * delaunay["D"]
            + term.lp * delaunay["LP"]
            + term.l * delaunay["L"]
            + term.f * delaunay["F"]
            + term.phase_arcsec
        )
        amp = _apply_eccentricity(term.amplitude, term.lp, t)
        if distance_term and term.scale_by_mean_distance:
            amp *= ELP_MEAN_DISTANCE_KM
        acc += amp * math.sin(_arg_rad(arg))
    return acc


def eval_serie_c(
    planetary: list[float],
    delaunay: dict[str, float],
    terms: list[SerieCTerm],
    *,
    distance_term: bool = False,
) -> float:
    acc = 0.0
    for term in terms:
        arg = term.phase_arcsec
        for i, mult in enumerate(term.planet_multipliers):
            arg += mult * planetary[i]
        arg += (
            term.d * delaunay["D"]
            + term.l * delaunay["L"]
            + term.f * delaunay["F"]
        )
        amp = term.amplitude
        if distance_term and term.scale_by_mean_distance:
            amp *= ELP_MEAN_DISTANCE_KM
        acc += amp * math.sin(_arg_rad(arg))
    return acc


def eval_serie_d(
    planetary: list[float],
    delaunay: dict[str, float],
    terms: list[SerieDTerm],
    *,
    distance_term: bool = False,
) -> float:
    acc = 0.0
    for term in terms:
        arg = term.phase_arcsec
        for i, mult in enumerate(term.planet_multipliers):
            arg += mult * planetary[i]
        arg += (
            term.d * delaunay["D"]
            + term.lp * delaunay["LP"]
            + term.l * delaunay["L"]
            + term.f * delaunay["F"]
        )
        amp = term.amplitude
        if distance_term and term.scale_by_mean_distance:
            amp *= ELP_MEAN_DISTANCE_KM
        acc += amp * math.sin(_arg_rad(arg))
    return acc


def _split_int_cluster(token: str) -> list[int]:
    """Expand glued IMCCE integers: '4-11' → [4,-11], '20-12-15' → [20,-12,-15]."""
    if "-" not in token:
        return [int(token)]
    if token.startswith("-"):
        rest = token[1:]
        if "-" in rest:
            chunks = rest.split("-")
            return [int("-" + chunks[0])] + [int("-" + c) for c in chunks[1:]]
        return [int(token)]
    chunks = token.split("-")
    return [int(chunks[0])] + [int("-" + c) for c in chunks[1:]]


def _expand_line_tokens(line: str) -> list[str]:
    """Expand merged IMCCE multiplier fields into separate integer tokens."""
    out: list[str] = []
    for token in line.split():
        if re.fullmatch(r"-?\d+(-\d+)+", token):
            out.extend(str(v) for v in _split_int_cluster(token))
        else:
            out.append(token)
    return out


def _parse_int_token(token: str) -> int:
    return int(token)


def _parse_serie_a_line(parts: list[str]) -> SerieATerm:
    return SerieATerm(
        d=_parse_int_token(parts[0]),
        lp=_parse_int_token(parts[1]),
        l=_parse_int_token(parts[2]),
        f=_parse_int_token(parts[3]),
        coeffs=tuple(float(parts[i]) for i in range(4, 11)),
    )


def _parse_serie_b_line(parts: list[str]) -> SerieBTerm:
    scale = len(parts) > 7 and float(parts[7]) >= _SENTINEL_MEAN_DISTANCE
    return SerieBTerm(
        zeta=_parse_int_token(parts[0]),
        d=_parse_int_token(parts[1]),
        lp=_parse_int_token(parts[2]),
        l=_parse_int_token(parts[3]),
        f=_parse_int_token(parts[4]),
        phase_arcsec=float(parts[5]),
        amplitude=float(parts[6]),
        scale_by_mean_distance=scale,
    )


def _parse_serie_c_line(parts: list[str]) -> SerieCTerm:
    planet = tuple(_parse_int_token(parts[i]) for i in range(8))
    d, l, f = _parse_int_token(parts[8]), _parse_int_token(parts[9]), _parse_int_token(parts[10])
    phase = float(parts[11])
    amp = float(parts[12])
    scale = len(parts) > 13 and float(parts[13]) >= _SENTINEL_MEAN_DISTANCE
    return SerieCTerm(
        planet_multipliers=planet,
        d=d,
        l=l,
        f=f,
        phase_arcsec=phase,
        amplitude=amp,
        scale_by_mean_distance=scale,
    )


def _parse_serie_d_line(parts: list[str]) -> SerieDTerm:
    planet = tuple(_parse_int_token(parts[i]) for i in range(7))
    d, lp, l, f = (
        _parse_int_token(parts[7]),
        _parse_int_token(parts[8]),
        _parse_int_token(parts[9]),
        _parse_int_token(parts[10]),
    )
    phase = float(parts[11])
    amp = float(parts[12])
    scale = len(parts) > 13 and float(parts[13]) >= _SENTINEL_MEAN_DISTANCE
    return SerieDTerm(
        planet_multipliers=planet,
        d=d,
        lp=lp,
        l=l,
        f=f,
        phase_arcsec=phase,
        amplitude=amp,
        scale_by_mean_distance=scale,
    )


SerieKind = Literal["A", "B", "C", "D"]


@dataclass
class ElpSection:
    serie: SerieKind
    coord: Literal["lon", "lat", "dist"]
    t_power: int
    use_cos: bool
    terms_a: list[SerieATerm]
    terms_b: list[SerieBTerm]
    terms_c: list[SerieCTerm]
    terms_d: list[SerieDTerm]


_SECTION_SPECS: list[tuple[str, SerieKind, Literal["lon", "lat", "dist"], int, bool]] = [
    ("ELP1", "A", "lon", 0, False),
    ("ELP2", "A", "lat", 0, False),
    ("ELP3", "A", "dist", 0, True),
    ("ELP4", "B", "lon", 0, False),
    ("ELP5", "B", "lat", 0, False),
    ("ELP6", "B", "dist", 0, False),
    ("ELP7", "B", "lon", 1, False),
    ("ELP8", "B", "lat", 1, False),
    ("ELP9", "B", "dist", 1, False),
    ("ELP10", "C", "lon", 0, False),
    ("ELP11", "C", "lat", 0, False),
    ("ELP12", "C", "dist", 0, False),
    ("ELP13", "C", "lon", 1, False),
    ("ELP14", "C", "lat", 1, False),
    ("ELP15", "C", "dist", 1, False),
    ("ELP16", "D", "lon", 0, False),
    ("ELP17", "D", "lat", 0, False),
    ("ELP18", "D", "dist", 0, False),
    ("ELP19", "D", "lon", 1, False),
    ("ELP20", "D", "lat", 1, False),
    ("ELP21", "D", "dist", 1, False),
    ("ELP22", "B", "lon", 0, False),
    ("ELP23", "B", "lat", 0, False),
    ("ELP24", "B", "dist", 0, False),
    ("ELP25", "B", "lon", 1, False),
    ("ELP26", "B", "lat", 1, False),
    ("ELP27", "B", "dist", 1, False),
    ("ELP28", "B", "lon", 0, False),
    ("ELP29", "B", "lat", 0, False),
    ("ELP30", "B", "dist", 0, False),
    ("ELP31", "B", "lon", 0, False),
    ("ELP32", "B", "lat", 0, False),
    ("ELP33", "B", "dist", 0, False),
    ("ELP34", "B", "lon", 2, False),
    ("ELP35", "B", "lat", 2, False),
    ("ELP36", "B", "dist", 2, False),
]


def _load_section(path: Path, serie: SerieKind) -> list:
    terms: list = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = _expand_line_tokens(line)
        if serie == "A":
            terms.append(_parse_serie_a_line(parts))
        elif serie == "B":
            terms.append(_parse_serie_b_line(parts))
        elif serie == "C":
            terms.append(_parse_serie_c_line(parts))
        else:
            terms.append(_parse_serie_d_line(parts))
    return terms


def load_elp_sections(coeff_dir: Path | None = None) -> list[ElpSection]:
    base = coeff_dir or Path(__file__).resolve().parents[2] / "DATA" / "reference" / "elp82b"
    sections: list[ElpSection] = []
    for fname, serie, coord, t_power, use_cos in _SECTION_SPECS:
        path = base / fname
        if not path.is_file():
            raise FileNotFoundError(f"Missing ELP coefficient file: {path}")
        raw = _load_section(path, serie)
        sections.append(
            ElpSection(
                serie=serie,
                coord=coord,
                t_power=t_power,
                use_cos=use_cos,
                terms_a=raw if serie == "A" else [],
                terms_b=raw if serie == "B" else [],
                terms_c=raw if serie == "C" else [],
                terms_d=raw if serie == "D" else [],
            )
        )
    return sections
