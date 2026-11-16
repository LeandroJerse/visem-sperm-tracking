import unittest
from unittest.mock import patch
from pathlib import Path
from scripts.analise.imagens_watershed_classe0 import lookup_from_plan, source_hash
from scripts.hibridos.videos_watershed_classe0 import participant_result, gallery

class DeliveryTests(unittest.TestCase):
    def test_video_gallery_names_watershed(self):
        with patch.object(Path,'write_text') as write:
            gallery(Path('gallery'),[])
            content=write.call_args.args[0]
            self.assertIn('<h1>Watershed híbrido</h1>',content)
            self.assertNotIn('Blobs',content)
    def test_source_hash_accepts_relative_posix_path(self):
        root=Path.cwd()
        self.assertEqual(source_hash(root/'data'/'image.jpg',{'data/image.jpg':'expected'},root),'expected')
    def test_selection_gallery_uses_frozen_samples(self):
        sample={'video_id':'13','frame':100,'split':'validation','group_id':'13','image':'C:/dataset/13_frame_100.jpg','annotation':'C:/dataset/13_frame_100.txt'}
        lookup=lookup_from_plan({'samples':[sample]})
        self.assertEqual(lookup[('13',100)]['image'],Path(sample['image']))
        self.assertEqual(lookup[('13',100)]['split'],'validation')
    def test_final_participant_graph_keeps_frozen_champion(self):
        def item(name,f1):return {'id':name,'summary':{'aggregate':{'principal':{'por_classe':{'0':{'f1':f1}}}}}}
        values=[item('s000',.9),item('s002',.5)]
        self.assertEqual(participant_result(values,'final','s002')['id'],'s002')
        self.assertEqual(participant_result(values,'selecao')['id'],'s000')
        with self.assertRaises(ValueError):participant_result(values,'final')

if __name__=='__main__':unittest.main()
