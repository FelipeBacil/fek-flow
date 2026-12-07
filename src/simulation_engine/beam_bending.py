"""Resposta de viga biapoiada com carga pontual — trabalho virtual, Euler-Bernoulli.

Recebe apenas Engineering Model, nunca CAD. NÃO estima concentradores locais,
flexão lateral, cisalhamento, torsão, cargas dinâmicas ou fadiga.
"""
from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_right

from engineering_model.sections import BeamSectionModel


@dataclass(frozen=True)
class BeamBendingResult:
    reaction_a_n: float
    reaction_b_n: float
    displacement_at_load_mm: float
    displacement_refinement_difference_pct: float
    max_sampled_nominal_bending_stress_mpa: float
    max_sampled_stress_x_mm: float
    source_sha256: str


def calculate_vertical_point_load(model: BeamSectionModel, support_a_mm: float,
                                  support_b_mm: float, load_x_mm: float,
                                  load_n: float, young_mpa: float) -> BeamBendingResult:
    """Carga N positiva para baixo; reações positivas para cima.

    Deflexão no ponto da carga: integral M(x)*m(x)/(E*Iyy(x)) dx.
    Entre seções medidas, Iyy é interpolado linearmente; a convergência deve
    ser comparada com nova amostragem geométrica, não apenas refinamento numérico.
    """
    xa, xb, xp = map(float, (support_a_mm, support_b_mm, load_x_mm))
    if not model.sections[0].x_mm <= xa < xp < xb <= model.sections[-1].x_mm:
        raise ValueError('Carga deve estar entre dois apoios dentro das seções disponíveis.')
    if young_mpa <= 0 or load_n <= 0:
        raise ValueError('E e P devem ser positivos.')

    l = xb - xa
    ra = load_n * (xb - xp) / l
    rb = load_n * (xp - xa) / l
    xs = [s.x_mm for s in model.sections]
    cuts = sorted({xa, xp, xb} | {x for x in xs if xa < x < xb})

    def section_at(x):
        i = min(max(bisect_right(xs, x) - 1, 0), len(xs) - 2)
        s0, s1 = model.sections[i:i+2]
        t = (x-s0.x_mm)/(s1.x_mm-s0.x_mm)
        inertia = s0.iyy_mm4 + t*(s1.iyy_mm4-s0.iyy_mm4)
        zc = s0.centroid_z_mm + t*(s1.centroid_z_mm-s0.centroid_z_mm)
        zlo = s0.z_min_mm + t*(s1.z_min_mm-s0.z_min_mm)
        zhi = s0.z_max_mm + t*(s1.z_max_mm-s0.z_max_mm)
        return inertia, zc, zlo, zhi

    def real_m(x):
        return ra*(x-xa) - load_n*max(0, x-xp)

    def virtual_m(x):
        return (xb-xp)/l*(x-xa) - max(0, x-xp)

    def integrand(x):
        return real_m(x)*virtual_m(x)/(young_mpa*section_at(x)[0])

    def simpson(subdivisions):
        result = 0.0
        for left,right in zip(cuts[:-1], cuts[1:]):
            h=(right-left)/subdivisions
            values=[integrand(left+i*h) for i in range(subdivisions+1)]
            result+=h/3*(values[0]+values[-1]+4*sum(values[1:-1:2])+2*sum(values[2:-1:2]))
        return result

    delta_coarse = simpson(2)
    delta_fine = simpson(8)
    difference = 100*abs(delta_fine-delta_coarse)/abs(delta_fine) if delta_fine else 0.0

    stresses = []
    for x in cuts:
        inertia,zc,zlo,zhi=section_at(x)
        extreme=max(abs(zlo-zc),abs(zhi-zc))
        stresses.append((abs(real_m(x))*extreme/inertia,x))
    sigma,x_max=max(stresses)
    return BeamBendingResult(ra,rb,delta_fine,difference,sigma,x_max,model.source_sha256)
