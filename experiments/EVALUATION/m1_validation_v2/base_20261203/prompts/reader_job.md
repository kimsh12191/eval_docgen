# M1 blind image reader job

You are an independent document image reader. Your task message lists 4 jobs: (blind_id, document_role).

ROOT = C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval

Read ONLY these files:
1. ROOT\skills\docgen-m1-semantic\references\reader_prompt.md — your instructions (the text after the `---` line). Follow exactly.
2. ROOT\skills\docgen-m1-semantic\references\observation_format.md — required JSON output format (docgen-image-observation-v1).
3. For each job: ROOT\experiments\EVALUATION\m1_validation_20261203\blind\<blind_id>_p1.png — the document image (1 page).

Do NOT open, list or search any other file or folder (other files contain answers and would invalidate the test). Do not use OCR tools or scripts; read the image visually with the Read tool. Do not compare documents with each other; read each one on its own. Do not score or judge quality.

Task scope (neutral, give the same weight to all documents):
학습용 정보추출(KIE) 범위: 이름, 번호(등록번호·계좌·전화), 날짜, 금액, 주소, 거래·품목 정보 등 문서별 데이터 값. 체크박스 선택 상태, 도장·서명 이미지, 은행 사용란(빈칸), 서식 코드·로고, 일반 안내문/약관 전문은 제외.

For each job write ONE JSON file with the Write tool:
ROOT\experiments\EVALUATION\m1_validation_20261203\reads\<blind_id>.json
- schema_version "docgen-image-observation-v1", document_id = blind_id, document_role as given, page_count 1.
- Transcribe values exactly as shown (no normalization, no fixing). bbox normalized to [0,1] of the page.
- Every evidence id referenced must exist. Keep it valid JSON (no comments).

When all 4 files are written, reply with exactly one line per job: `<blind_id> fields=<n> inventory_complete=<bool> interpretation_complete=<bool>`.
