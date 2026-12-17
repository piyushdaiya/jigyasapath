"""Existing managed enrollment and session boundary, with an explicit local tutor extension."""
from pilot_r6.server import ManagedHandler, ManagedServer
from .tutor import GenerativeTutor


class GenerativeHandler(ManagedHandler):
    def post(self):
        if self.path == '/api/jp-poc/tutor':
            if not self.role(self.identity(),'student'):
                return None
            return self.reply(200,self.server.tutor.answer(self.json_body(8192)))
        return super().post()


class GenerativeServer(ManagedServer):
    def __init__(self,dist,state,gateway=None):
        super().__init__(dist,state)
        self.tutor=GenerativeTutor(gateway)
        self.RequestHandlerClass=GenerativeHandler
