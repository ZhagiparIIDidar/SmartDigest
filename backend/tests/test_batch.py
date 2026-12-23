import json
from unittest.mock import patch
from backend.app.processing.gemini_agent import GeminiAgent
from backend.app.processing.pipeline import MessagePipeline
from types import SimpleNamespace

def test_batch(monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY','test')
    a = GeminiAgent()
    messages = [SimpleNamespace(id=str(i),text='Сдать до пятницы') for i in range(21)]
    def reply(req,timeout):
        chunk = json.loads(json.loads(req.data)['contents'][0]['parts'][0]['text'])
        rows = [dict(id=x['id'],category='Учёба',priority='high',is_task=True,
                     deadline_text='завтра' if x['id']=='0' else 'до пятницы') for x in reversed(chunk)]
        from io import BytesIO
        return BytesIO(json.dumps(dict(candidates=[dict(content=dict(parts=[dict(text=json.dumps(rows))]))])).encode())
    with patch('backend.app.processing.gemini_agent.urlopen',side_effect=reply) as call:
        r = MessagePipeline(a).process_batch(messages)
        assert call.call_count==2 and len(r)==21 and a.last_mode=='gemini'
        assert r['0']['deadline_text'] is None
        assert r['20']==dict(category='study',importance='high',is_task=True,deadline_text='до пятницы')
