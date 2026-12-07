"""Executa o protótipo FEK de STEP multi-corpos até flexão nominal biapoiada."""
from __future__ import annotations
import argparse
import json
import math
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import cadquery as cq
from geometry_engine.step_sections import read_step_section_model
from simulation_engine.beam_bending import calculate_vertical_point_load


def main() -> None:
    p = argparse.ArgumentParser(description='FEK FES-006: STEP -> seções -> viga (ensaio inicial).')
    p.add_argument('step', type=Path, help='Caminho do arquivo .STEP/.STP')
    p.add_argument('--support-a', type=float, required=True, help='Apoio A: X mm')
    p.add_argument('--support-b', type=float, required=True, help='Apoio B: X mm')
    p.add_argument('--load-x', type=float, required=True, help='Carga: X mm')
    p.add_argument('--load-n', type=float, required=True, help='Carga para baixo em N')
    p.add_argument('--young-mpa', type=float, required=True, help='Módulo E em MPa')
    p.add_argument('--pitch-mm', type=float, default=50.0, help='Passo de corte em mm (padrão: 50)')
    p.add_argument('--output', type=Path, default=Path('fek_step_bending.json'))
    args = p.parse_args()
    if args.pitch_mm <= 0:
        p.error('--pitch-mm precisa ser positivo')

    imported = cq.importers.importStep(str(args.step))
    solids = imported.solids().vals()
    if not solids:
        raise ValueError('STEP não contém sólidos válidos.')
    x0 = min(s.BoundingBox().xmin for s in solids)
    x1 = max(s.BoundingBox().xmax for s in solids)
    length = x1 - x0
    if length <= 0.01:
        raise ValueError('Comprimento X nulo ou unidade incompatível; verificar STEP.')
    eps = min(0.1, length / 1000)
    cuts = [x0 + eps, x1 - eps]
    cuts.extend(x0 + i*args.pitch_mm for i in range(1, math.ceil(length/args.pitch_mm))
                if x0 + i*args.pitch_mm < x1 - eps)
    cuts.extend((args.support_a, args.support_b, args.load_x))

    model = read_step_section_model(args.step, cuts)
    result = calculate_vertical_point_load(model, args.support_a, args.support_b,
                                           args.load_x, args.load_n, args.young_mpa)
    payload = {
        'specification': 'FES-006 R00',
        'status': 'prototype_not_homologated',
        'reference_frame': 'X longitudinal, Y/Z section; bending about Y',
        'unit_warning': 'Confirme dimensões e unidades do STEP no CAD; importação presumida em mm.',
        'body_count': model.body_count,
        'model_sha256': model.source_sha256,
        'x_envelope_mm': [x0,x1],
        'section_count': len(model.sections),
        'input': {'support_a_mm': args.support_a, 'support_b_mm': args.support_b,
                  'load_x_mm': args.load_x, 'load_n': args.load_n,
                  'young_mpa': args.young_mpa, 'pitch_mm': args.pitch_mm},
        'result': asdict(result),
        'sections': [asdict(s) for s in model.sections],
        'limitation': 'Apenas tensão nominal de flexão e flecha na carga: não é resultado FEA nem tensão local.',
    }
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(payload,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:payload[k] for k in ('body_count','x_envelope_mm','section_count','result')},
                     indent=2,ensure_ascii=False))
    print('Relatório salvo:',args.output.resolve())


if __name__ == '__main__':
    main()
