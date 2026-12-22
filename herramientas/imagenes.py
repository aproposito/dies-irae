"""Recorta los 19 detalles del díptico de Van Eyck (Met 33.92ab, CC0). Uso: imagenes.py panel_izq.jpg panel_der.jpg"""
import subprocess,sys,os
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../imagenes/')
C=[(1,1000,760,568),(1,1060,170,440),(1,995,100,240),(1,1000,1005,568),(1,1090,480,370),(1,1165,172,240),(1,1000,875,260),(1,1000,165,568),(0,270,290,320),(0,140,270,572),(1,1110,740,330),(0,225,1365,290),(0,470,1310,250),(1,1000,308,260),(1,995,560,260),(1,1000,1330,568),(0,262,1248,200),(0,140,1240,572),(0,140,107,572)]
for n,(p,x,y,w) in enumerate(C,1):
    k=1801/855.5; x=(x-855.5*p)*k; w=w*k; h=w*9/16
    subprocess.run(['ffmpeg','-v','error','-y','-i',sys.argv[1+p],'-vf',f'crop={int(w)}:{int(h)}:{int(x)}:{int(y*k)},scale=960:540:flags=lanczos,eq=brightness=0.03:gamma=1.12','-q:v','5',O+f'{n:02d}.jpg'],check=True)
