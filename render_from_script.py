# render_from_script.py: python render_from_script.py scripts/<name>.json [more.json]
# Reads a reel script, makes the voiceover with ElevenLabs (secret ELEVENLABS_API_KEY), renders out/<name>.mp4 and out/<name>.txt (caption).
import json, os, sys, urllib.request
from edu_reel import render

def tts(text, voice, path):
    body = json.dumps({'text': text, 'model_id': 'eleven_multilingual_v2',
                       'voice_settings': {'stability': 0.5, 'similarity_boost': 0.75}}).encode()
    req = urllib.request.Request('https://api.elevenlabs.io/v1/text-to-speech/' + voice, data=body,
        headers={'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
    with open(path, 'wb') as f:
        f.write(urllib.request.urlopen(req).read())

os.makedirs('out', exist_ok=True)
for sp in sys.argv[1:]:
    name = os.path.splitext(os.path.basename(sp))[0]
    cfg = json.load(open(sp))
    voice = cfg.get('voice_id', 'nPczCjzI2devNBz1zQrb')
    audio = []
    for i, sc in enumerate(cfg['scenes']):
        p = f'out/{name}_a{i}.mp3'
        tts(sc['voice'], voice, p)
        audio.append(p)
    total = render(cfg, f'out/{name}.mp4', audio=audio)
    open(f'out/{name}.txt', 'w').write(cfg.get('caption', ''))
    for a in audio:
        os.remove(a)
    print(name, 'done', round(total, 1), 'seconds')
