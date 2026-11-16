"""Resume panels with a certified duplicate-condition replay for classic Blobs."""
from scripts.pequenos.paineis.painel import *
from scripts.pequenos.paineis.reuso.executor import run_identical_panel


def dispatch(plan, items, phase):
    if plan['key']=='blobs_classico' and phase in ('selection','final'):
        return run_identical_panel(plan,items,phase)
    return run_panel(plan,items,phase)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true');args=parser.parse_args()
    if INDEX.exists():index=read(INDEX)
    else:
        plans=build_plans()
        index=dict(status='prepared',plans=plans,panels={},inventory_sha256=file_digest(INVENTORY))
        save(INDEX,index)
    if args.prepare:
        print('PREPARED',list(index['plans']));return
    if file_digest(INVENTORY)!=index['inventory_sha256']:raise ValueError('inventory changed')
    inventory=read(INVENTORY);plans=copy.deepcopy(index['plans'])
    for phase in ('selection_images','selection','final'):
        if phase=='selection':
            for key,plan in plans.items():
                summary=read(Path(index['panels'][key+'/selection_images'])/'resumo.json')
                chosen=choose_candidate(summary['trials'],'selection_images')
                plan['conditions']=[c for c in plan['conditions'] if c['id'] in ('frozen','k1',chosen)]
                plan['models']={k:v for k,v in plan['models'].items() if k in {c['id'] for c in plan['conditions']}}
        if phase=='final':
            for key,plan in plans.items():
                selection=Path(index['panels'][key+'/selection']);summary=read(selection/'resumo.json')
                locked=dict(freeze(summary['trials'],'selection'),conditions=plan['conditions'],models=plan['models'],reference=plan['reference'],
                            selection_summary_sha256=file_digest(selection/'resumo.json'))
                path=selection/'congelamento.json'
                if path.exists() and read(path)!=locked:raise ValueError('freeze changed')
                save(path,locked);plan['freeze']=locked
            index['freezes']={key:plan['freeze'] for key,plan in plans.items()};save(INDEX,index)
        items=[s for s in inventory['samples' if phase=='selection_images' else 'videos'] if s['split']==('selection' if phase=='selection_images' else phase)]
        jobs={key:plan for key,plan in plans.items() if key+'/'+phase not in index['panels']}
        with ProcessPoolExecutor(max_workers=3) as pool:
            futures={pool.submit(dispatch,plan,items,phase):key for key,plan in jobs.items()}
            for future in as_completed(futures):
                key=futures[future];index['panels'][key+'/'+phase]=future.result();index['status']=phase+'_running';save(INDEX,index)
                print('PANEL DONE',key,phase,index['panels'][key+'/'+phase],flush=True)
    index['status']='computed_pending_audit';save(INDEX,index)


if __name__=='__main__':main()
