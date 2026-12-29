"""Health, SAM3 segmentation and real multimodal tool-call check, outside the 50 episodes."""
import os,base64,io,json
import httpx
from PIL import Image,ImageDraw
from rua_harness.runtime.episode import TOOLS

with httpx.Client(timeout=180,trust_env=False) as c:
    def post(url,body):
        r=c.post(url,json=body)
        if not r.is_success: raise RuntimeError((r.status_code,r.text[:650]))
        return r.json()
    sam=os.environ['SAM3_URL']
    health=c.get(sam+'/health').raise_for_status().json()
    assert health.get('ok')
    im=Image.new("RGB",(512,512),"white")
    ImageDraw.Draw(im).rectangle((100,110,260,270),fill="red")
    buf=io.BytesIO()
    im.save(buf,format='PNG')
    img=base64.b64encode(buf.getvalue()).decode()
    info=post(sam+'/image',{'png_b64':img})
    masks=post(sam+'/segment',{'image_id':info['image_id'],'text':'red square'})
    assert 'masks' in masks
    print('SAM3_OK',health['gpu'],len(masks['masks']))
    url=os.environ['API_BASE']
    assert c.get(url).raise_for_status().json()['model']==os.environ['MODEL']
    body={'model':os.environ['MODEL'],'messages':[{'role':'user','content':[
        {'type':'text','text':'You control a robot. Inspect the scene. Call the python tool now with code print(robot.state()).'},
        {'type':'image_url','image_url':{'url':'data:image/png;base64,'+img}}]}],
        'max_tokens':512,'tools':TOOLS,'tool_choice':'auto'}
    msg=post(url+'/chat/completions',body)['choices'][0]['message']
    calls=msg.get('tool_calls') or []
    if not calls or calls[0]['function']['name']!='python':
        raise RuntimeError('No python tool call. Check template/parser or inspect output: '+str(msg)[:500])
    args=calls[0]['function']['arguments']
    assert (json.loads(args) if isinstance(args,str) else args).get('code')
    print('MODEL_TOOL_OK',os.environ['MODEL'])
