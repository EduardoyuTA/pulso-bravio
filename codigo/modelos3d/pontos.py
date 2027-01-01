"""Acha os pontos do corpo (ombro, cotovelo, mão, quadril, joelho, pé) em cada quadro desenhado.

Precisa do modelo de pose do MediaPipe em dados/pose.task (Apache-2.0). Saída: dados/pontos.json, usado por poses.py.
"""
from pathlib import Path
import mediapipe as mp,numpy as np,json,cv2
from mediapipe.tasks import python as P
from mediapipe.tasks.python import vision as V
from PIL import Image,ImageDraw
D=Path(__file__).resolve().parent/'dados';R=str(Path(__file__).resolve().parents[2]/'jogo/assets')+'/'
d=json.load(open(R+'sprites.json'))
L=V.PoseLandmarker.create_from_options(V.PoseLandmarkerOptions(base_options=P.BaseOptions(model_asset_path=str(D/'pose.task')),min_pose_detection_confidence=.1,min_pose_presence_confidence=.1))
C=[(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(27,31),(28,32),(0,7),(0,8)]
res={}
for n in ['umbra','elastica']:
    s=Image.open(R+n+'.webp').convert('RGBA');cells=[(k,i,f) for k,v in d['chars'][n]['anims'].items() for i,f in enumerate(v['frames'])]
    N=10;g=Image.new('RGB',(N*220,((len(cells)-1)//N+1)*260),(110,120,130));D=ImageDraw.Draw(g)
    for j,(k,i,f) in enumerate(cells):
        w,h=f['w']*2,f['h']*2;S=max(w,h)+160;c=Image.new('RGBA',(S,S),(150,155,160,255));im=s.crop((f['x']*2,f['y']*2,f['x']*2+w,f['y']*2+h));ox,oy=(S-w)//2,(S-h)//2;c.alpha_composite(im,(ox,oy))
        best=None
        for z in (1,1.6):
            q=c.convert('RGB').resize((int(S*z),)*2,Image.LANCZOS);r=L.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.array(q)))
            if r.pose_landmarks:
                sc=np.mean([p.visibility for p in r.pose_landmarks[0]])
                if best is None or sc>best[0]: best=(sc,r)
        x0,y0=(j%N)*220,(j//N)*260;t=c.convert('RGB').resize((220,220));g.paste(t,(x0,y0+20));D.text((x0+4,y0+4),f'{k}{i} {best[0] if best else 0:.2f}',fill='white')
        if best:
            a=best[1].pose_landmarks[0];wl=best[1].pose_world_landmarks[0]
            # unidades do desenho, origem na âncora, y para cima
            res[f'{n}/{k}{i}']={'p':[[(p.x*S-ox)/2-f['ax'],f['ay']-(p.y*S-oy)/2,p.visibility] for p in a],'w':[[p.x,p.y,p.z] for p in wl]}
            for u,v in C: D.line([(x0+a[u].x*220,y0+20+a[u].y*220),(x0+a[v].x*220,y0+20+a[v].y*220)],fill=(255,80,80) if v%2==0 else (80,255,80),width=2)
    g.save(D/f'conferir_{n}.png')
json.dump(res,open(D/'pontos.json','w'));print(len(res))
