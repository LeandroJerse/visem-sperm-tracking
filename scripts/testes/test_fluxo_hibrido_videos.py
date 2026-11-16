import unittest
import tempfile
from pathlib import Path
import cv2
import numpy as np
import imageio_ffmpeg
from scripts.hibridos.fluxo_limiarizacao import assert_partitions,canonical,shortlist,detection_rows


class VideoFlowTests(unittest.TestCase):
    def test_overlap_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'leakage'):assert_partitions(['11'],['11'],['14'])

    def test_boundary_tie_is_not_broken_by_id(self):
        rows=[{'id':str(i),'aggregate':{'por_grupo':{'individuos':{'f1':.5}}}} for i in range(6)]
        with self.assertRaisesRegex(ValueError,'tie'):shortlist(rows)

    def test_cosmetic_id_does_not_duplicate_configuration(self):
        a={'config':{'family':'limiarizacao','method':'sauvola','id':'one'},'options':{'kernel':'linear','C':1},'threshold':1}
        b={**a,'config':{**a['config'],'id':'two','margin':3}}
        self.assertEqual(canonical(a),canonical(b))

    def test_overlay_preserves_coordinates(self):
        row=detection_rows(np.array([[1,2,3,4]]),np.array([2]))[0]
        self.assertEqual(row['caixa_x_px'],1);self.assertEqual(row['classe'],2)

    def test_h264_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'clip.mp4'
            writer=imageio_ffmpeg.write_frames(str(path),(1280,584),fps=49,codec='libx264',pix_fmt_in='bgr24',pix_fmt_out='yuv420p',macro_block_size=1,ffmpeg_log_level='error',output_params=['-movflags','+faststart','-threads','1'])
            writer.send(None)
            for _ in range(4):writer.send(np.full((584,1280,3),100,np.uint8))
            writer.close();cap=cv2.VideoCapture(str(path));count=0
            self.assertAlmostEqual(cap.get(cv2.CAP_PROP_FPS),49.)
            while True:
                ok,frame=cap.read()
                if not ok:break
                self.assertEqual(frame.shape,(584,1280,3));count+=1
            cap.release();self.assertEqual(count,4)


if __name__=='__main__':unittest.main()
