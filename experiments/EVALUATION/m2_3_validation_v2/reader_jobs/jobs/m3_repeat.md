# Blind image reader job m3_repeat

Metric: m3. Read ONLY this job, ../m3_reader_prompt.md, and the exact image files listed below.
Do not inspect parent experiment files, other jobs, other reads, scene/HTML/oracle/manifest/results/selection files.
Use view_image to actually inspect every page. Do not infer answers from image filenames, other documents, or generator structure.
Each listed document is independent. Do not compare documents. Never execute scripts written by other readers.
Write raw JSON to reads/independent/m3_repeat/<blind_id>.json under the experiment root.
Add reader_provenance with context_independence=true, method=visual_image_read, and list of image_paths.
Keep unknowns honest. A complete inventory may contain unknown tables. Do not invent missing boundaries.
For M2 ALSO record x_edges and y_edges in image pixel coordinates estimated from the visible grid. If uncertain omit axes. Include page and region_hint.
For M3 use page-relative 0..100 xyxy. Include ALL pages; never infer missing pages as blank.
No scores and no reference/candidate correspondence. Save each document before moving to the next.

## DW37A4W64
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\DW37A4W64\page_1.png

## DD6XAPSKR
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\DD6XAPSKR\page_1.png

## DUPZDCLFX
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\DUPZDCLFX\page_1.png

## NPFTS6B7U
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\NPFTS6B7U\page_1.png

## NCJHQMGTN
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\NCJHQMGTN\page_1.png

## NMGAHAEN6
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\NMGAHAEN6\page_1.png

## NCT9DTQBM
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\NCT9DTQBM\page_1.png
C:\Users\hanati\Desktop\김수현\개발\docgen_eval\html_docgen_eval\experiments\EVALUATION\m2_3_validation_v2\blind\NCT9DTQBM\page_2.png
