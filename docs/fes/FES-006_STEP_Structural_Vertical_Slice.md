# FES-006 — STEP para flexão nominal (R00)

**Status:** prova de conceito; validada apenas com STEP sintético, não homologada para longarina real.

## Pesquisa e objetivo
Extrair seções YZ de **todos** os corpos sólidos de um STEP e criar um Engineering Model de seções para uma análise de flexão global de Euler-Bernoulli.

## Arquitetura
STEP versionado (SHA-256) → Geometry Engine (CadQuery/OpenCascade) → Engineering Model (seções: A, centroide, Iyy, Izz, Iyz, envelope e corpo de origem) → Simulation Engine (reação, flecha na carga, tensão nominal). Somente Geometry Engine lê CAD. Seções são uma projeção do STEP, **não** substituem o futuro Engineering Model B-Rep completo.

## Matemática e unidades
X longitudinal, YZ seção, carga vertical Z. mm, mm², mm⁴, N e MPa.
A=ΣAi; ȳ=ΣAi·yi/A; z̄=ΣAi·zi/A.
Iyy=Σ[Iyy,i+Ai(zi-z̄)²]; Izz=Σ[Izz,i+Ai(yi-ȳ)²].
Iyz=Σ[Iyz,i+Ai(yi-ȳ)(zi-z̄)].
Reações de viga biapoiada: RA=P(xB-xP)/(xB-xA), RB=P(xP-xA)/(xB-xA).
Pelo trabalho virtual: δ(xP)=∫ M(x)m(x)/(E Iyy(x)) dx.
Tensão nominal de flexão: σ=M(x)(z-z̄)/Iyy(x).

## Dados
BeamSectionModel: source_step, source_sha256, unit, body_count, sections. CrossSection: x_mm, area_mm2, centroid_y_mm, centroid_z_mm, iyy_mm4, izz_mm4, iyz_mm4, y/z minima/maxima, contributing_body_ids. Result: reações, flecha na carga, diferença de refinamento de quadratura, tensão nominal máxima **amostrada**, posição crítica amostrada.

## Bloqueios e limites
Conferir escala/unidades contra dimensões conhecidas do CAD. Seção fora do envelope ou vazia é erro. Corpos sobrepostos no mesmo plano são erro para evitar dupla contagem. Projeção não descarta o STEP original. Não estimar Kt, tensão em soldas, plasticidade, cortante, torsão, apoios elásticos, tensões de contato, dinâmica ou fadiga. Iyy entre cortes é interpolada: refinar malha de estações e comparar com CAD.

## Validação
3 sólidos (alma+mesas), seção 100×200 mm, tf=10, tw=6, web=180: A=3080 mm², Iyy=20.982.666,6667 mm⁴, Izz=1.669.906,6667 mm⁴. P=1000 N no centro de L=800 mm, E=205000 MPa: RA=RB=500 N, flecha=P L³/(48EIyy), tensão nominal=(P L/4)*100/Iyy. Ensaiar STEP real após instalar CadQuery e comparar seções com SolidWorks.