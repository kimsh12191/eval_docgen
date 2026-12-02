# 완전한 평가 입력

- [v9](v9/): 실제 서식 6종, 후보 39개. 각 문서 폴더의 `example_x1/x2.png`가 원천, `gen_*.html`/`var_*.html`과 대응 x1/x2 PNG가 후보다.
- [u2](u2/): 합성 기준 4종, 후보 61개. 각 문서 폴더의 `I.html`/`I_p1.png`가 원천, 나머지 HTML·PNG가 후보다. manifest와 변형 설명도 같은 폴더에 보존했다.

정확한 샘플 단위 대응은 [samples.csv](../samples.csv)를 따른다. 원천 자기 자신과 대체 해상도는 별도 생성 샘플로 세지 않는다.
