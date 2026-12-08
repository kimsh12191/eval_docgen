A: 30 source field types, 29 candidate. 29 TP by semantic type; FN: 장번호 (searched whole candidate page, no synonym). FP 0. Combined source cells split in candidate: equivalent granularity.
B_schema: 30 belongs_to + paired(기준일,가격) + qualified_by(원->가격)=32 source edges; candidate 31 matched; missing belongs_to(장번호->header). 문서확인번호 group header vs 발급 block treated as equivalent document-metadata group. One-to-one mapping by role, no duplicate ambiguity beyond 공용 rows (record schema collapsed).
Instance: source 8 record checks valid; candidate 10 record checks valid (공용 부 row 1층 is compatible with 공용 role).
Small-defect verification: reinspected both images; 장번호 confirmed absent (paired context, not independent). Controls: 고유번호, 가격 pairing, 공용 row 4 all match.
