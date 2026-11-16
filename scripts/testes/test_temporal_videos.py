import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import cv2,numpy as np
from scripts.temporais.frames import file_digest
from scripts.temporais.videos import stream_windows,PlayableWriter,select_video_candidates,freeze_selection

class VideoTests(unittest.TestCase):
    def test_scheduler_accepts_explicit_image_job(self):
        from concurrent.futures import ThreadPoolExecutor
        from scripts.temporais.painel import execute_video_phase
        index={'panels':{}}
        def job(plan,samples,phase):return Path('synthetic')/phase
        with patch('scripts.temporais.painel.ProcessPoolExecutor',ThreadPoolExecutor),patch('scripts.temporais.painel.save'),patch('scripts.temporais.painel._video_job',side_effect=AssertionError('wrong worker')):
            execute_video_phase([('blobs_classico',{},[])],index,'historical_panel',job_function=job)
        self.assertIn('blobs_classico/historical_panel',index['panels'])

    def test_images_precede_videos_and_all_freezes_precede_final(self):
        from scripts.temporais import painel
        keys=[f'{f}_{v}' for f in ('limiarizacao','blobs','watershed') for v in ('classico','hibrido')]
        index={'rounds':{key+'/round5':'synthetic' for key in keys},'panels':{}};events=[]
        cfg=[dict(id='k1',k=1,method='mean'),dict(id='mean_k3',k=3,method='mean')]
        summary={'trials':[dict(id=c['id'],condition=c,summary={'aggregate':{'por_grupo':{'individuos':{'f1':.5}}}}) for c in cfg]}
        inventory={'samples':[{'split':s} for s in ('validation','selection')],'videos':[{'split':s} for s in ('selection','final')]}
        def read(path):
            if Path(path)==painel.INDEX:return index
            if Path(path).name=='inventario_validado.json':return inventory
            if Path(path).name=='resumo.json':return summary
            raise AssertionError(path)
        def phase(jobs,state,name,**kwargs):
            events.append(name)
            for key,_,_ in jobs:state['panels'][key+'/'+name]='tmp/synthetic_schedule_never_written/'+key+'/'+name
        def save(path,data):
            if Path(path).name=='congelamento.json':events.append('freeze')
        with patch.object(painel,'read',read),patch.object(painel,'save',save),patch.object(painel,'snapshot',return_value={}),patch.object(painel,'post_development_plan',return_value=dict(conditions=cfg,models={},reference={})),patch.object(painel,'execute_video_phase',phase),patch.object(painel,'image_panel',side_effect=AssertionError('must dispatch image workers')):
            painel.run_panels()
        self.assertEqual(events[:3],['historical_panel','selection_images','selection'])
        self.assertEqual(events[3:-1],['freeze']*6)
        self.assertEqual(events[-1],'final')

    def test_video_worker_budget_reserves_cpu_capacity(self):
        from scripts.temporais.painel import video_worker_count
        self.assertEqual([video_worker_count(n) for n in (1,8,16,24,32,64)],[1,1,2,3,4,4])
        from scripts.temporais.painel import video_opencv_threads
        self.assertEqual([video_opencv_threads(n) for n in (1,8,16,32,64)],[1,4,4,4,4])

    def test_process_workers_supported(self):
        from concurrent.futures import ProcessPoolExecutor
        from scripts.temporais.painel import video_worker_count
        count=video_worker_count()
        with ProcessPoolExecutor(max_workers=count) as pool:
            futures=[pool.submit(abs,-i) for i in range(1,count+1)]
            self.assertEqual([f.result(timeout=30) for f in futures],list(range(1,count+1)))

    def test_video_scheduler_preserves_completed_jobs_on_failure(self):
        from concurrent.futures import ThreadPoolExecutor
        from scripts.temporais.painel import execute_video_phase
        def job(plan,videos,phase):
            if plan['id']=='failed':raise ValueError('synthetic failure')
            return Path('synthetic')/plan['id']
        index={'panels':{}}
        jobs=[('blobs_classico',{'id':'ok'},[]),('blobs_hibrido',{'id':'failed'},[])]
        with patch('scripts.temporais.painel.ProcessPoolExecutor',ThreadPoolExecutor),patch('scripts.temporais.painel._video_job',job),patch('scripts.temporais.painel.save'):
            with self.assertRaises(RuntimeError):execute_video_phase(jobs,index,'selection')
        self.assertIn('blobs_classico/selection',index['panels']);self.assertNotIn('blobs_hibrido/selection',index['panels']);self.assertEqual(len(index['video_errors']),1)

    def test_stream_edges_and_playable_export(self):
        Path('tmp').mkdir(exist_ok=True)
        with TemporaryDirectory(dir='tmp') as directory:
            source=Path(directory)/'source.mp4';writer=cv2.VideoWriter(str(source),cv2.VideoWriter_fourcc(*'mp4v'),10,(64,48))
            for i in range(12):writer.write(np.full((48,64,3),i*15,np.uint8))
            writer.release();video=dict(video_path=str(source),video_sha256=file_digest(source))
            rows=list(stream_windows(video,4));self.assertEqual(len(rows),12)
            self.assertEqual(rows[0][3],(0,1,2,3));self.assertEqual(rows[-1][3],(8,9,10,11))
            output=PlayableWriter(Path(directory)/'visible.mp4',(64,48),10)
            for _,frames,target,_ in rows:output.add(frames[target])
            result=output.close(12);self.assertEqual(result['frames'],12)
    def test_final_cannot_select_and_missing_pair_rejected(self):
        with self.assertRaises(ValueError):select_video_candidates({'split':'final'},{'trials':[]})
        with self.assertRaises(ValueError):select_video_candidates({'split':'selection'},{'trials':[]})
        with self.assertRaises(ValueError):freeze_selection({'split':'final'}, {})

    def test_changed_temporal_parameters_rejected_after_freeze(self):
        from scripts.temporais.painel import video_panel
        conditions=[dict(id='k1',method='mean',k=1),dict(id='mean_k3',method='mean',k=3)]
        summary={'aggregate':{'por_grupo':{'individuos':{'f1':.5}}}}
        frozen=freeze_selection(dict(split='selection',trials=[dict(id=c['id'],condition=c,summary=summary) for c in conditions]),{'native_reference':{}})
        plan=dict(family='blobs',variant='classico',round=5,models={},reference={},conditions=[conditions[0],dict(conditions[1],k=5)],freeze=frozen)
        Path('tmp').mkdir(exist_ok=True)
        with TemporaryDirectory(dir='tmp') as directory,patch('scripts.temporais.painel.ROOT',Path(directory)),patch('scripts.temporais.painel.FrozenPredictor',side_effect=AssertionError('must reject before inference')):
            with self.assertRaises(ValueError):video_panel(plan,[],'final')

    def test_complete_video_panel_uses_all_frames_and_sparse_gallery(self):
        from scripts.temporais.painel import video_panel
        from scripts.temporais.planos import read
        Path('tmp').mkdir(exist_ok=True)
        with TemporaryDirectory(dir='tmp') as directory:
            root=Path(directory).resolve();source=root/'source.mp4';writer=cv2.VideoWriter(str(source),cv2.VideoWriter_fourcc(*'mp4v'),10,(64,48))
            for i in range(5):writer.write(np.zeros((48,64,3),np.uint8))
            writer.release();annotation=root/'annotation.txt';annotation.write_text('0 0.5 0.5 0.2 0.2',encoding='utf-8')
            video=dict(video_path=str(source),video_sha256=file_digest(source),participant='13',split='selection',annotations=[dict(frame_index=i,path=str(annotation),sha256=file_digest(annotation)) for i in range(5)])
            conditions=[dict(id='k1',method='mean',k=1),dict(id='mean_k3',method='mean',k=3)]
            plan=dict(family='blobs',variant='classico',round=5,reference={},models={},conditions=conditions)
            def fake(*args):return dict(boxes=np.array([[25.6,19.2,12.8,9.6]]),labels=np.array([0]),scores=None,label_semantics='native_classes')
            with patch('scripts.temporais.painel.ROOT',root),patch('scripts.temporais.painel.FrozenPredictor',return_value=fake):batch=video_panel(plan,[video],'selection')
            self.assertEqual(len(read(batch/'predicoes_k1.json')),5)
            self.assertEqual(len(read(batch/'midias.json')),2)
            self.assertEqual(len(read(batch/'imagens/manifesto.json')),4)
            self.assertEqual(read(batch/'resumo.json')['trials'][0]['summary']['aggregate']['por_grupo']['individuos']['tp'],5)

if __name__=='__main__':unittest.main()
