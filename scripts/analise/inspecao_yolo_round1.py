"""Prepare traceable contact sheets from saved media; visual review remains manual."""
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

from scripts.modernos.yolo.dataset import digest, read, save
from scripts.modernos.yolo.executar_round1 import INDEX


def prepare(index_path: Path = INDEX) -> Path:
    index = read(index_path)
    panels = {'r1c01': index['control']['panels']}
    for condition in ('r1c02', 'r1c03'):
        panels[condition] = index['conditions'][condition]['panels']
        if set(panels[condition]) != {'selection_images', 'selection', 'final'}:
            raise ValueError('round1 is incomplete')
    output = index_path.parent / 'inspecao_visual_20261122'
    output.mkdir(exist_ok=True)
    records = []

    def contact(name, frames, source):
        width, row_height = 1280, 550
        sheet = Image.new('RGB', (width, row_height * len(frames)), 'white')
        draw = ImageDraw.Draw(sheet)
        for j, (label, im) in enumerate(frames):
            im = im.copy()
            im.thumbnail((width, row_height - 30))
            draw.text((10, j * row_height + 8), label, fill='black')
            sheet.paste(im, (0, j * row_height + 30))
        target = output / (name + '.png')
        sheet.save(target)
        records.append(dict(contact=str(target), contact_sha256=digest(target), sources=source,
                            visual_review='pending'))

    for condition, phases in panels.items():
        for phase, location in phases.items():
            batch = Path(location)
            cards = [c for c in read(batch / 'imagens/manifesto.json') if c['config'] == 'yolo']
            if phase == 'selection_images' or condition == 'r1c01':
                for participant in sorted({str(c['participant']) for c in cards}, key=int):
                    group = sorted([c for c in cards if str(c['participant']) == participant], key=lambda c:c['frame'])
                    selected = [group[i] for i in sorted({0, len(group) // 2, len(group) - 1})]
                    frames, sources = [], []
                    for card in selected:
                        path = batch / 'imagens' / card['src']
                        frames.append((f'{condition} | {phase} | participant {participant} | frame {card["frame"]}', Image.open(path)))
                        sources.append(dict(path=str(path), sha256=digest(path), frame=card['frame']))
                    contact(f'{condition}_{phase}_{participant}', frames, sources)
            else:
                for media in read(batch / 'midias.json'):
                    path = Path(media['path'])
                    participant = path.stem.rsplit('_', 1)[-1]
                    capture = cv2.VideoCapture(str(path))
                    frames, sources = [], []
                    try:
                        for frame in [0, media['frames'] // 2, media['frames'] - 1]:
                            capture.set(cv2.CAP_PROP_POS_FRAMES, frame)
                            ok, pixels = capture.read()
                            if not ok or round(capture.get(cv2.CAP_PROP_POS_FRAMES)) != frame + 1:
                                raise ValueError(f'cannot decode requested frame: {path}, {frame}')
                            image = Image.fromarray(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGB))
                            frames.append((f'{condition} | {phase} | participant {participant} | MP4 frame {frame}', image))
                            sources.append(dict(path=str(path), sha256=media['sha256'], frame=frame))
                    finally:
                        capture.release()
                    contact(f'{condition}_{phase}_{participant}', frames, sources)
    manifest = output / 'manifesto.json'
    save(manifest, dict(status='prepared_pending_visual_review', index_sha256=digest(index_path),
                        policy='first, middle, last saved gallery card or decoded MP4 frame per participant',
                        contacts=records))
    print(manifest, len(records), 'contact sheets', sum(len(r['sources']) for r in records), 'sampled frames')
    return manifest


if __name__ == '__main__':
    prepare()
