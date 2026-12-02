# 과거 브랜치 통합 보관

현행 작업 브랜치는 `exp-a/u2-gpt-followup`이다. 이 브랜치는 과거 7개 브랜치의 파일과 커밋 이력을 보존한다. 서로 다른 버전의 코드를 섞어서 실행하지 않는다.

각 snapshots 하위 폴더는 해당 브랜치 HEAD의 Git tree와 정확히 일치한다. 통합 커밋의 부모에 원래 HEAD를 모두 연결하여 커밋 이력도 보존했다.

| 원래 브랜치 | 보존 커밋 | 파일 |
|---|---|---|
| archive/pre-cleanup-2026-12-01 | `b5d6314da5629cc3541b989d7cb1b24a2e965a28` | [snapshot](snapshots/archive--pre-cleanup-2026-12-01/) |
| exp-a/measurement-validity | `3ae8733e3ec2d7082170db9888c3d2b3a6ec063d` | [snapshot](snapshots/exp-a--measurement-validity/) |
| exp-a/metric-controls-v10 | `269a26be4e97002a3456f1696c5473c3dab9fd69` | [snapshot](snapshots/exp-a--metric-controls-v10/) |
| exp-a/six-metric-report | `de45cc605288e7fe9be0180987e0f4a02c484cda` | [snapshot](snapshots/exp-a--six-metric-report/) |
| exp-a/unified-v1-review | `1817a690b9c6b4c03de32373c4a39045a490c03a` | [snapshot](snapshots/exp-a--unified-v1-review/) |
| exp-a/unified-vlm-evaluator | `37014ea2d10b8dd4aef794a3f8d8d2284980ccf3` | [snapshot](snapshots/exp-a--unified-vlm-evaluator/) |
| test/connect-check | `d04774e8ad872b55383a60f86aff9950287ad2fc` | [snapshot](snapshots/test--connect-check/) |

보존일: 2026-12-02. 현행 작업 브랜치의 파일과 커밋은 변경하지 않았다.
