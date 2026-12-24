import sys, glob, os
from faster_whisper import WhisperModel
m = WhisperModel('small', device='cpu', compute_type='int8')
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.m4a'))):
    segs, _ = m.transcribe(f, language='en')
    t = ' '.join(s.text.strip() for s in segs); n = os.path.basename(f)[:-4]
    open(os.path.join(sys.argv[2], n + '.txt'), 'w', encoding='utf-8').write(t); print('==', n); print(t, flush=True)
