"""Default offline; opt-in bounded generation; never release an invalid draft."""
from .proof import input_for, verify
from .gateway import GatewayHold
from tutor.service import solve


class GenerativeTutor:
    def __init__(self, gateway=None):
        self.gateway = gateway
        self.counts = {lang:{k:0 for k in ('requests','attempts','gateway_responses','released','deterministic','fallback','unsupported','gateway_failures','draft_rejections')} for lang in ('mr','hi')}

    def answer(self,data):
        baseline=solve(data)
        counts=self.counts[data['language']]
        counts['requests']+=1
        if baseline['route']=='unsupported':
            counts['unsupported']+=1
            return baseline
        request=input_for(data)
        if self.gateway is None or request is None:
            counts['deterministic']+=1
            return baseline
        counts['attempts']+=1
        confirmed=0
        try:
            response=self.gateway.complete(request)
            counts['gateway_responses']+=1
            confirmed=1
            answer=verify(response['draft'],request)
        except (GatewayHold,ValueError,TypeError,KeyError,ZeroDivisionError,RecursionError):
            counts['fallback']+=1
            counts['draft_rejections' if confirmed else 'gateway_failures']+=1
            return baseline | {'route':'fallback','model_calls':confirmed,'gateway_attempts':1}
        counts['released']+=1
        return baseline | {'answer':answer,'route':'verified-generated','model_calls':1,'gateway_attempts':1}
