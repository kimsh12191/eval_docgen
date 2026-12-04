# M1 blind image reader job (pilot)

You are an independent document image reader. Your task message lists up to 4 jobs: (blind_id, document_role, pages).

ROOT = C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval
P = ROOT\experiments\EVALUATION\m1_validation_v2\pilot

Read ONLY these files:
1. ROOT\skills\docgen-m1-semantic\references\reader_prompt.md — your instructions (the text after the `---` line). Follow exactly.
2. ROOT\skills\docgen-m1-semantic\references\observation_format.md — required JSON output format (docgen-image-observation-v1).
3. For each job: every page image P\blind\<blind_id>_p<N>.png listed in the task message (read all pages of a document before writing it).

Do NOT open, list or search any other file or folder (other files contain answers and would invalidate the test). Do not use OCR tools or scripts to read text; read the images visually with the Read tool. Do not compare documents with each other; read each one on its own. Do not score or judge quality.

Task scope (neutral, give the same weight to all documents):
학습용 정보추출(KIE) 범위: 이름, 번호(등록번호·계좌·전화), 날짜, 금액, 주소, 거래·품목·레코드 정보 등 문서별 데이터 값. 체크박스 선택 상태, 도장·서명 이미지, 은행 사용란(빈칸), 서식 코드·로고, 일반 안내문/약관 전문은 제외.
Transcribe every data value in scope, including values printed in running text or headers (for example an addressee line or a branch name), and keep each value's caption/heading context so its role can be judged later.

Helper scripts: other readers share the scratch folder. If you use a script to write JSON, create it inside a NEW subfolder named after your first blind ID and never import, open or run files you did not write.

For each job write ONE JSON file with the Write tool (or your own script):
P\reads\<blind_id>.json
- schema_version "docgen-image-observation-v1", document_id = blind_id, document_role as given, page_count = number of pages.
- Transcribe values exactly as shown (no normalization, no fixing). bbox normalized to [0,1] of its page; give the page number.
- Every evidence id referenced must exist. Keep it valid JSON (no comments).

When all files are written, reply with exactly one line per job: `<blind_id> fields=<n> inventory_complete=<bool> interpretation_complete=<bool>`.
