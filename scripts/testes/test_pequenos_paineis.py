import unittest
from scripts.pequenos.paineis.painel import choose_candidate, freeze, validate_replay, sources, validate_replay_inputs


def trial(cid, score):
    return dict(id=cid, condition=dict(id=cid, k=1),
                summary=dict(aggregate=dict(por_grupo=dict(individuos=dict(f1=score)))))


class Panels(unittest.TestCase):
    def test_replay_rejects_other_pixels_or_frame_mapping(self):
        item=dict(id='13:0',participant='13',split='selection',video_path='v',video_sha256='a',width=640,height=480,fps=49,frame_count=1470,frame_index=0,annotation_sha256='x',annotation_path='a')
        previous={'samples':[item]}
        validate_replay_inputs(previous,[item],'selection_images')
        for changed in (dict(item,video_sha256='b'),dict(item,frame_index=1),dict(item,fps=50)):
            with self.assertRaises(ValueError):validate_replay_inputs(previous,[changed],'selection_images')
        with self.assertRaises(ValueError):validate_replay_inputs(previous,[item,item],'selection_images')

    def test_source_paths_keep_algorithm_archive_namespace(self):
        paths=sources()
        self.assertTrue(any(p.startswith('algoritmos/') for p in paths))
        self.assertFalse(any('\\' in p for p in paths))

    def test_candidate_survives_negative_comparison(self):
        rows=[trial('frozen',.8),trial('k1',.7),trial('r4c01',.4)]
        self.assertEqual(choose_candidate(rows,'selection_images'),'r4c01')
        with self.assertRaises(ValueError):choose_candidate(rows,'final')

    def test_promotion_requires_both_controls_and_tie_preserves_reference(self):
        rows=[trial('frozen',.8),trial('k1',.9),trial('r4c01',.85)]
        self.assertEqual(freeze(rows,'selection')['winner'],'frozen')
        rows[-1]=trial('r4c01',.9)
        self.assertEqual(freeze(rows,'selection')['winner'],'frozen')
        rows[-1]=trial('r4c01',.91)
        self.assertEqual(freeze(rows,'selection')['winner'],'r4c01')
        with self.assertRaises(ValueError):freeze(rows,'final')
        with self.assertRaises(ValueError):freeze(rows[1:],'selection')

    def test_replay_rejects_missing_duplicate_or_changed_truth(self):
        row=dict(id='13:0',annotations=[[0,1,2,3,4]],boxes=[],labels=[])
        expected={'13:0':row['annotations']}
        validate_replay([row],expected)
        for rows in ([],[row,row],[dict(row,annotations=[])]):
            with self.assertRaises(ValueError):validate_replay(rows,expected)


if __name__=='__main__':unittest.main()
