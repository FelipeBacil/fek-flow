"""Adaptador STEP/B-Rep -> EngineeringModel de seções YZ.

O Geometry Engine é o único módulo que acessa o STEP e OpenCascade.
As seções são uma projeção: o STEP original é retido e identificado por SHA-256.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Iterable

import cadquery as cq
from engineering_model.sections import BeamSectionModel, CrossSection


def read_step_section_model(path: str | Path, x_stations_mm: Iterable[float]) -> BeamSectionModel:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    xs = sorted(set(float(x) for x in x_stations_mm))
    if len(xs) < 2:
        raise ValueError('Forneça pelo menos duas estações de corte distintas.')

    # Nunca utilizar a função legada read_step(): ela seleciona apenas o corpo 0.
    imported_shape = cq.importers.importStep(str(source))
    solids = imported_shape.solids().vals()
    if not solids:
        raise ValueError('STEP não contém sólidos: superfície/shell exige rota própria.')

    x_min = min(s.BoundingBox().xmin for s in solids)
    x_max = max(s.BoundingBox().xmax for s in solids)
    if xs[0] < x_min - 1e-6 or xs[-1] > x_max + 1e-6:
        raise ValueError(f'Cortes fora do envelope longitudinal: {x_min:g}..{x_max:g} mm.')

    sections = []
    for x in xs:
        plane = cq.Face.makePlane(basePnt=(x, 0, 0), dir=(1, 0, 0))
        pieces = []  # (body id, face, area, y, z, inertia yy, zz, yz)
        for body_id, solid in enumerate(solids, start=1):
            for face in solid.intersect(plane).Faces():
                area = float(face.Area())
                if area <= 1e-8:
                    continue
                center = face.Center()
                tensor = face.matrixOfInertia(face)  # centroide da FACE, mm^4
                pieces.append((body_id, face, area, center.y, center.z,
                               tensor[1][1], tensor[2][2], -tensor[1][2]))
        if not pieces:
            raise ValueError(f'Seção vazia em X={x:g} mm.')

        # Corpos que se sobrepõem no plano causariam dupla contagem de material.
        for i, a in enumerate(pieces):
            for b in pieces[i + 1:]:
                if a[0] != b[0] and a[1].intersect(b[1]).Area() > 1e-5:
                    raise ValueError(f'Sólidos sobrepostos na seção X={x:g} mm: corpos {a[0]} e {b[0]}.')

        area = sum(p[2] for p in pieces)
        yc = sum(p[2] * p[3] for p in pieces) / area
        zc = sum(p[2] * p[4] for p in pieces) / area
        iyy = sum(p[5] + p[2] * (p[4] - zc) ** 2 for p in pieces)
        izz = sum(p[6] + p[2] * (p[3] - yc) ** 2 for p in pieces)
        iyz = sum(p[7] + p[2] * (p[3] - yc) * (p[4] - zc) for p in pieces)
        sections.append(CrossSection(
            x_mm=x, area_mm2=area, centroid_y_mm=yc, centroid_z_mm=zc,
            iyy_mm4=iyy, izz_mm4=izz, iyz_mm4=iyz,
            y_min_mm=min(p[1].BoundingBox().ymin for p in pieces),
            y_max_mm=max(p[1].BoundingBox().ymax for p in pieces),
            z_min_mm=min(p[1].BoundingBox().zmin for p in pieces),
            z_max_mm=max(p[1].BoundingBox().zmax for p in pieces),
            contributing_body_ids=tuple(sorted({p[0] for p in pieces}))))

    return BeamSectionModel(source_step=str(source), source_sha256=sha256(source.read_bytes()).hexdigest(),
                            body_count=len(solids), sections=tuple(sections))
