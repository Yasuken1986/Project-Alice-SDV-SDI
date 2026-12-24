"""Common rational coefficient and operand catalog for Prueba B."""
from dataclasses import dataclass


BASES = {"SDV": ("rr_b", "mt_9", "instrumental"), "SDI": ("k_e", "mt_8", "vocals-full")}
GUIDE_ROLES = {"SDV": "instrumental-full", "SDI": "vocals-full"}
MODELS = ("mt_171", "mt_4", "mt_163", "mt_189", "mt_81")


@dataclass(frozen=True)
class Weights:
    """Base numerator and auxiliary numerators under one positive denominator."""
    base_numerator: int
    denominator: int
    auxiliaries: tuple[tuple[str, int], ...]


def active_weights(weights):
    if (type(weights) is not Weights or type(weights.denominator) is not int
            or weights.denominator <= 0 or type(weights.base_numerator) is not int
            or weights.base_numerator <= 0 or type(weights.auxiliaries) is not tuple):
        raise ValueError("invalid common denominator, base numerator or auxiliary terms")
    terms = {}
    for term in weights.auxiliaries:
        if (type(term) is not tuple or len(term) != 2 or type(term[0]) is not str
                or term[0] not in MODELS or term[0] in terms
                or type(term[1]) is not int or term[1] < 0):
            raise ValueError("invalid or duplicate auxiliary weight")
        terms[term[0]] = term[1]
    if weights.base_numerator + sum(terms.values()) != weights.denominator:
        raise ValueError("numerators must sum exactly to the denominator")
    active = {model: num for model, num in terms.items() if num}
    for num in (weights.base_numerator, *active.values()):
        if num / weights.denominator == 0.0:
            raise ValueError("positive coefficient underflows FLOAT64")
    return active
