"""Join three 40-frame cycles. The closure frame 40 never plays twice."""
from pathlib import Path
import sys,subprocess,json
d=Path(sys.argv[1]).resolve()
root=d/'visuals'; frames=root/'frames'
mp4=root/'Moss11_Walk_IP.mp4'
if mp4.exists(): raise FileExistsError(str(mp4))
if sorted(p.name for p in frames.glob('walk_*.png'))!=['walk_%04d.png'%i for i in range(40)]: raise ValueError('Missing/extra frame')
subprocess.run(['ffmpeg','-nostdin','-v','error','-n','-stream_loop','2','-framerate','30','-start_number','0',
                '-i',str(frames/'walk_%04d.png'),'-frames:v','120','-an','-c:v','libx264','-threads','4','-preset','medium',
                '-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)],check=True)
v=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries',
      'stream=codec_name,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(mp4)]))
s,=v['streams']
if s['r_frame_rate']!='30/1' or int(s['nb_read_frames'])!=120 or abs(float(s['duration'])-4)>1e-4:
    raise ValueError(v)
(root/'video.json').write_text(json.dumps(v,indent=2)+'\n',encoding='utf8')
print(v)
