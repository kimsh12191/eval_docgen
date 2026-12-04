"""Compare a designated vertical boundary in two adjacent row bands on raster images."""
import numpy as np
from PIL import Image
from m2_physical import compare_table

def structure_verdict(reference, candidate):
    result = compare_table(reference, candidate)
    result['structure_exact_match'] = None if result['structure_score'] is None else (
        result['preserved_1to1_cells'] == result['reference_cells'] == result['candidate_cells'])
    return result

def vertical_lines(path, band):
    gray = np.asarray(Image.open(path).convert('L'))
    y0, y1 = band
    if not 0 <= y0 < y1 <= gray.shape[0]:
        raise ValueError('row band outside image')
    columns = np.flatnonzero(((gray[y0:y1] < 125).mean(axis=0)) >= .85)
    runs = np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1)
    return [float(run.mean()) for run in runs if len(run)]

def read_boundary(path, bands, interval):
    lines = [vertical_lines(path, band) for band in bands]
    targets = [[v for v in row if interval[0] <= v <= interval[1]] for row in lines]
    if any(len(t) != 1 for t in targets) or any(len(row)<2 for row in lines):
        return {'status':'unresolved','lines':lines}
    width = lines[0][-1] - lines[0][0]
    delta = targets[1][0] - targets[0][0]
    return {'status':'measured','lines':lines,'width':width,'offset_px':delta,'offset_fraction':delta/width}

def compare_boundary(reference, candidate, repeat_bound):
    if any(r['status']!='measured' for r in (reference,candidate)):
        return {'alignment':'unresolved'}
    error = abs(reference['offset_fraction']-candidate['offset_fraction'])
    return {'alignment':'within_repeat_bound' if error <= repeat_bound else 'changed',
            'error_fraction':error,'error_reference_px':error*reference['width']}
