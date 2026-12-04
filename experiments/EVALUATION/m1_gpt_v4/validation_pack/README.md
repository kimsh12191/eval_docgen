# M1 v4.1 내부망 검증 팩

이 디렉터리 전체를 승인된 내부망 경로로 복사한다. 원본과 동일한 PNG를 Git blob으로 복제했으며 외부 참조가 필요 없다.

- inputs/manifest.json: 주 평가 41쌍 (모델 생성 24, 통제 9, 필드 ladder 4, 관계 ladder 4).
- inputs/manifest_supplementary.json: 과거 원시 판독 진단 8쌍, 독립 gold 없음. 주 평가와 분리.
- inputs/images/: 68 PNG, 64 문서 세트. 익명 파일명과 페이지 순서.
- skill_snapshot/: 공식 M1 v4.1 스킬과 핵심 명세의 복사본. 연구/legacy 링크는 전체 저장소에서만 해석 가능하며 평가에 필수 아님.
- reference_only/: 케이스 대응표, 과거 scoped 결과, 원본 이미지 hash. **모델 입력 금지.**

## 실행
1. python verify_pack.py
2. 모델에는 skill_snapshot 지침 및 inputs manifest에 명시된 케이스별 이미지만 전달. 각 source/candidate를 독립 컨텍스트에서 읽고 관측 결과를 동결한 후 매칭. 모델이 저장소 전체를 탐색하지 않도록 한다.
3. 모델명/버전/반복 번호별 m1.json 및 관측/매칭/근거를 보존. metric_id=M1_semantic_v4_1; scoring_policy=edit_cap_p05_v1; raw_score, score, edit_ops, unknown 보존. 독립 fresh read 5회 이상 권장.
4. 평가 동결 후 reference_only를 열어 비교. 기존 결과는 비블라인드 scoped pilot이며 독립 gold 아님. self-pair/공유 원본은 독립 표본이 아니다. 제공 페이지에 한정되며 전체 다페이지 문서 보장은 없다. 불완전한 관계는 unknown/null 규칙을 유지.
5. 원본 PNG를 변경하거나 추가 마스킹하지 않았다. 개인정보/금융정보가 있을 수 있으므로 사내 보안 규정에 따라 사용하고 반입 승인 여부를 확인한다.

Source revision: be8dda92f872ef081fca2790604e4fd77a8375ce
