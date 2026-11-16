"""Call-local reuse across inference cuts with exact record identity guards."""
from copy import deepcopy
import json


class CutFitCache:
    def __init__(self, fit, on_fit=None):
        self.fit=fit;self.on_fit=on_fit;self.cache={};self.actual_fits=0

    def __call__(self, records, options, config, threshold, mining):
        if not records or any(r['split']!='train' for r in records):
            raise ValueError('only training records allowed')
        canonical=deepcopy(config);canonical['recovery_threshold']=0.
        # Record object identity is stable in this call; disallow cross-dataset reuse.
        key=(tuple(id(r) for r in records),json.dumps([options,canonical,threshold,mining],sort_keys=True))
        if key not in self.cache:
            model,trace=self.fit(records,options,canonical,threshold,mining)
            self.cache[key]=(model,trace);self.actual_fits+=1+trace['rounds']
            if self.on_fit:self.on_fit(self.actual_fits,trace)
        model,trace=self.cache[key]
        result=dict(model);result['config']=deepcopy(config)
        return result,deepcopy(trace)
