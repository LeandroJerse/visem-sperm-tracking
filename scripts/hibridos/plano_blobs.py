"""First controlled geometry experiment for the independent blobs pipeline."""
from copy import deepcopy


def candidates(previous):
    if previous['config']['family'] != 'blobs':
        raise ValueError('Expected blobs baseline')
    box = previous['config']['classic']['caixa']
    if box['modo'] != 'margem':
        raise ValueError('Round1 requires margin-box control')
    rows = [deepcopy(previous)]
    for pixels in (0, 2, 4, 6, 8):
        if pixels == box['pixels']:
            continue
        item = deepcopy(previous)
        item['config']['classic']['caixa']['pixels'] = pixels
        rows.append(item)
    for index, item in enumerate(rows, 1):
        item['id'] = f'r1c{index:02d}'
    return rows
