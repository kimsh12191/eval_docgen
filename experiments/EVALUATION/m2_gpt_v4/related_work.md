# M2 research references and decisions

| Work | Reuse | Limit |
|---|---|---|
| [LayoutGMN (CVPR 2021)](https://arxiv.org/abs/2012.06547) | Semantic/spatial node attributes, relative geometry between elements | Learned embedding not run; fixed M1 identity and transparent L-infinity displacement instead |
| [CARTE](https://github.com/naver-ai/carte) | Directed cell adjacency and matched-edge overlap | Original parameter-free matching not run; v2 overlap components retained |
| [GriTS](https://arxiv.org/abs/2203.12555) | Prior topology baseline for actual HTML mutations | Global lattice refinement penalty |
| [PubTabNet TEDS-Struct implementation](https://github.com/ibm-aur-nlp/PubTabNet/blob/master/src/metric.py) | Tree edit structure-only idea | Not executed; representation dependence |
| [Prior physical v2](../m2_3_validation_v2/REPORT.md) | Cell topology and conditional geometry, existing controls | Geometry-dependent alignment can mistake row removal for merges |

Full method and limitations in TECHNICAL_REPORT.md. LayoutGMN direct PDF endpoint inaccessible; primary indexed excerpts and abstract reviewed. No claim of reproducing original learned or adjacency metric.
