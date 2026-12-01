"""Create review-only portrait videos from synthetic browser captures; no imported data.
Run browser_check.py first. Requires Pillow and FFmpeg, installed separately.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, wave, struct, subprocess, tempfile, argparse
ROOT=Path(__file__).resolve().parents[1]; A=ROOT/'assets'
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
BG='#0d191e'; INK='#edf5f2'; JADE='#7ce0c5'; MUTED='#a3b9ba'; GOLD='#e5ba72'
# Use installed fonts only. No font files distributed.
fonts=[Path('/usr/share/fonts/truetype/dejavu'),Path('C:/Windows/Fonts')]
def font(size,bold=False):
 for folder in fonts:
  for name in (['DejaVuSans-Bold.ttf','arialbd.ttf'] if bold else ['DejaVuSans.ttf','arial.ttf']):
   f=folder/name
   if f.exists():return ImageFont.truetype(str(f),size)
 raise RuntimeError('Install a suitable system font')
def sound(path):
 rate=48000; duration=24; chords=[(130.81,196,261.63,329.63),(110,164.81,220,261.63),(146.83,220,293.66,349.23),(130.81,196,261.63,329.63),(98,146.83,196,246.94),(130.81,196,261.63,329.63)]
 with wave.open(str(path),'wb') as w:
  w.setparams((1,2,rate,duration*rate,'NONE','not compressed'))
  buf=bytearray()
  for n in range(rate*duration):
   t=n/rate; k=min(5,int(t/4)); local=t%4; env=min(1,local/.45,(4-local)/.45)*min(1,t/.5,(duration-t)/.9)
   chord=chords[k]; pad=sum(math.sin(2*math.pi*f*t)*(.72 if i==0 else .25) for i,f in enumerate(chord))*.065
   pulse=(math.sin(2*math.pi*chord[int(local*2)%4]*2*t)*math.exp(-5*(local%.5))*.035)
   buf.extend(struct.pack('<h',int(32767*env*(pad+pulse))))
  w.writeframes(buf)
def render(h,scene):
 im=Image.new('RGB',(1080,h),BG);d=ImageDraw.Draw(im)
 def txt(x,y,s,size=32,color=INK,bold=False):d.text((x,y),s,font=font(size,bold),fill=color)
 def line(y):d.line((66,y,1014,y),fill='#30464a',width=2)
 def image(name,y,maxh=630,crop=None):
  pic=Image.open(A/name).convert('RGB');pic=pic.crop(crop) if crop else pic;pic.thumbnail((948,maxh),Image.Resampling.LANCZOS)
  x=(1080-pic.width)//2;im.paste(pic,(x,y));d.rectangle((x-1,y-1,x+pic.width,y+pic.height),outline='#345058',width=2);return y+pic.height
 top=84 if h==1350 else 154;txt(66,top,'APP STUDIO / 03  •  WORKING CAPITAL',25,JADE,True);line(top+52);y=top+100
 if scene==0:
  txt(66,y,'€800,000 overdue.',70,INK,True);txt(66,y+96,'Where do you start?',63,JADE,True);txt(66,y+200,'€1.25m in opening receivables',37,MUTED)
  end=image('media-ageing.png',y+285,650);txt(66,end+38,'64% overdue  •  €250k over 60 days',32,GOLD,True)
 elif scene==1:
  txt(66,y,'Prioritise the worklist.',62,INK,True);txt(66,y+95,'Exposure + urgency + payment history',36,MUTED);end=image('media-ranking.png',y+195,580)
  txt(66,end+45,'Aster Industrial',48,JADE,True);txt(66,end+115,'€235k overdue  /  €210k eligible',36,INK);txt(66,end+175,'€25k disputed — route separately',33,GOLD)
 elif scene==2:
  txt(66,y,'Turn insight into action.',58,INK,True);txt(66,y+90,'Example: Horizon Equipment',38,JADE,True);end=image('media-action.png',y+170,470)
  txt(66,end+45,'Manual priority: 1',42,INK,True);txt(66,end+110,'Owner: Finance team  •  Committed',33,MUTED);txt(66,end+170,'€30,000 assumed recovery',46,JADE,True);txt(66,end+235,'An action plan is not a cash posting.',30,MUTED)
 elif scene==3:
  txt(66,y,'Model cash recovery.',64,INK,True);txt(66,y+95,'Default scenario — overrides reset',37,MUTED);end=image('media-scenario.png',y+175,620)
  txt(66,end+32,'€330,250',73,JADE,True);txt(66,end+125,'illustrative receipts within 30 days',32,INK)
 elif scene==4:
  txt(66,y,'Translate into liquidity.',59,INK,True);txt(66,y+100,'€760,000 eligible overdue',39,MUTED);end=image('media-kpis.png',y+195,210)
  txt(66,end+50,'€919,750',72,INK,True);txt(66,end+141,'remaining opening receivables',32,MUTED);txt(66,end+215,'−10.05 days',72,JADE,True);txt(66,end+308,'equivalent snapshot DSO reduction',32,MUTED);txt(66,end+360,'Assumptions only. No new invoices or write-offs.',25,MUTED)
 else:
  txt(66,y+90,'Receivables',87,INK,True);txt(66,y+205,'Intelligence.',87,JADE,True);txt(66,y+348,'From overdue balances',41,INK);txt(66,y+410,'to collection decisions.',41,INK);line(y+515);txt(66,y+560,'BUILD. SHOW. SHARE.',39,JADE,True);txt(66,y+642,'Private review edition · source release pending',26,MUTED)
 line(h-128);txt(66,h-94,'SYNTHETIC DATA  /  SCENARIO, NOT FORECAST',23,MUTED,True);txt(930,h-94,f'{scene+1:02}/06',22,JADE)
 return im
sound(out/'V03_original_score.wav')
for h,name in [(1350,'LinkedIn'),(1920,'Vertical')]:
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp); lines=[]
  for i in range(6):
   f=tmp/f'scene{i}.png';render(h,i).save(f);lines.extend([f"file '{f.as_posix()}'",'duration 4'])
  lines.append(f"file '{(tmp/'scene5.png').as_posix()}'");(tmp/'list.txt').write_text('\n'.join(lines)+'\n')
  subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(tmp/'list.txt'),'-i',str(out/'V03_original_score.wav'),'-t','24','-r','30','-c:v','libx264','-threads','2','-pix_fmt','yuv420p','-crf','18','-c:a','aac','-b:a','160k','-movflags','+faststart',str(out/f'V03_{name}_REVIEW.mp4')],check=True)
