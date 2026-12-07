"""Contrato de dados de seções do Engineering Model — unidades N/mm/MPa."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class CrossSection:
    x_mm: float
    area_mm2: float
    centroid_y_mm: float
    centroid_z_mm: float
    iyy_mm4: float
    izz_mm4: float
    iyz_mm4: float
    y_min_mm: float
    y_max_mm: float
    z_min_mm: float
    z_max_mm: float
    contributing_body_ids: tuple[int, ...]

    def __post_init__(self):
        if self.area_mm2 <= 0 or self.iyy_mm4 <= 0 or self.izz_mm4 <= 0:
            raise ValueError('Área e inércias de seção devem ser positivas.')
        if self.iyy_mm4 * self.izz_mm4 <= self.iyz_mm4 ** 2:
            raise ValueError('Tensor de inércia de área não positivo definido.')


@dataclass(frozen=True)
class BeamSectionModel:
    """Projeção do Engineering Model para cálculo de viga; não substitui B-Rep."""
    source_step: str
    source_sha256: str
    body_count: int
    sections: tuple[CrossSection, ...]
    unit: str = 'mm'

    def __post_init__(self):
        if self.body_count <= 0 or self.unit != 'mm' or len(self.sections) < 2:
            raise ValueError('Modelo inválido: requer corpos, >=2 seções e unidades mm.')
        xs = [sec.x_mm for sec in self.sections]
        if xs != sorted(set(xs)):
            raise ValueError('Seções devem estar ordenadas e sem posições repetidas.')
