"""One headless EGL ES 3.0 pbuffer, explicit textureLod samples, RGBA8 readback.
Python ctypes binding for the limited call set below. No external context or device is modified.
"""
import ctypes as c
import os
import numpy as np


VERT=b"""#version 300 es
void main(){
    vec2 q=vec2(float((gl_VertexID << 1) & 2),float(gl_VertexID & 2));
    gl_Position=vec4(q*2.0-1.0,0.0,1.0);
}"""
FRAG=b"""#version 300 es
precision highp float;
uniform highp sampler2D atlas;
uniform highp sampler2D locations;
out vec4 color;
void main(){
    vec2 uv=texelFetch(locations,ivec2(int(gl_FragCoord.x),0),0).xy;
    color=textureLod(atlas,uv,floor(gl_FragCoord.y)*0.5);
}"""

I=c.c_int
P=c.c_void_p
S=c.c_char_p
E=0x3038
TEX=0x0DE1
RGBA=0x1908
BYTE=0x1401
WIDTH=4096
ROWS=15


def array(*x):
    return (I*len(x))(*x)


def binder(lib):
    def attach(desc):
        for line in desc.strip().splitlines():
            name,signature=line.strip().split()
            types=[{'i':I,'p':P,'s':S,'v':None}[s] for s in signature]
            f=getattr(lib,name)
            f.restype=types[0]
            f.argtypes=types[1:]
    return attach


class Probe:
    def __init__(self):
        os.environ['EGL_PLATFORM']='surfaceless'
        os.environ['LIBGL_ALWAYS_SOFTWARE']='1'
        os.environ['MESA_SHADER_CACHE_DISABLE']='true'
        e=self.e=c.CDLL('libEGL.so.1')
        g=self.g=c.CDLL('libGLESv2.so.2')
        binder(e)("""
        eglGetDisplay pp
        eglInitialize ippp
        eglBindAPI ii
        eglChooseConfig ipppip
        eglCreatePbufferSurface pppp
        eglCreateContext ppppp
        eglMakeCurrent ipppp
        eglDestroySurface ipp
        eglDestroyContext ipp
        eglTerminate ip
        eglGetError i
        """)
        d=self.d=e.eglGetDisplay(None)
        def ok(x):
            if not x:
                raise RuntimeError('EGL initialization failed '+hex(e.eglGetError()))
            return x
        ok(e.eglInitialize(d,None,None))
        ok(e.eglBindAPI(0x30A0))
        attr=array(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3021,8,E)
        config=P()
        count=I()
        ok(e.eglChooseConfig(d,attr,c.byref(config),1,c.byref(count)))
        ok(count.value)
        self.surface=ok(e.eglCreatePbufferSurface(d,config,array(0x3057,WIDTH,0x3056,ROWS,E)))
        self.context=ok(e.eglCreateContext(d,config,None,array(0x3098,3,E)))
        ok(e.eglMakeCurrent(d,self.surface,self.surface,self.context))
        binder(g)("""
        glGetString si
        glGetError i
        glDisable vi
        glCreateShader ii
        glShaderSource viipp
        glCompileShader vi
        glGetShaderiv viip
        glGetShaderInfoLog viipp
        glCreateProgram i
        glAttachShader vii
        glLinkProgram vi
        glGetProgramiv viip
        glGetProgramInfoLog viipp
        glUseProgram vi
        glGetUniformLocation iis
        glUniform1i vii
        glGenTextures vip
        glActiveTexture vi
        glBindTexture vii
        glTexParameteri viii
        glTexImage2D viiiiiiiip
        glGenerateMipmap vi
        glViewport viiii
        glDrawArrays viii
        glReadPixels viiiiiip
        """)
        self.device={k:g.glGetString(t).decode() for k,t in
            [('vendor',0x1F00),('renderer',0x1F01),('version',0x1F02),('glsl',0x8B8C)]}
        g.glDisable(0x0BD0)  # no dithering
        prog=g.glCreateProgram()
        status=I()
        log=c.create_string_buffer(4096)
        for kind,src in ((0x8B31,VERT),(0x8B30,FRAG)):
            shader=g.glCreateShader(kind)
            string=S(src)
            g.glShaderSource(shader,1,c.byref(string),None)
            g.glCompileShader(shader)
            g.glGetShaderiv(shader,0x8B81,c.byref(status))
            if not status.value:
                g.glGetShaderInfoLog(shader,len(log),None,log)
                raise RuntimeError(log.value)
            g.glAttachShader(prog,shader)
        g.glLinkProgram(prog)
        g.glGetProgramiv(prog,0x8B82,c.byref(status))
        if not status.value:
            g.glGetProgramInfoLog(prog,len(log),None,log)
            raise RuntimeError(log.value)
        g.glUseProgram(prog)
        textures=(I*2)()
        g.glGenTextures(2,textures)
        for i,key in enumerate([b'atlas',b'locations']):
            g.glUniform1i(g.glGetUniformLocation(prog,key),i)
            g.glActiveTexture(0x84C0+i)
            g.glBindTexture(TEX,textures[i])
            g.glTexParameteri(TEX,0x2801,0x2703 if i==0 else 0x2600)  # trilinear / nearest
            g.glTexParameteri(TEX,0x2800,0x2601 if i==0 else 0x2600)
            g.glTexParameteri(TEX,0x2802,0x812F)
            g.glTexParameteri(TEX,0x2803,0x812F)
        self.check()

    def check(self):
        code=self.g.glGetError()
        if code:
            raise RuntimeError('GL error '+hex(code))

    def samples(self,rgba,coordinates):
        g=self.g
        image=np.ascontiguousarray(rgba,dtype=np.uint8)
        xy=np.ascontiguousarray(coordinates,dtype=np.float32)
        if image.ndim!=3 or image.shape[2]!=4 or xy.ndim!=2 or xy.shape[1]!=2 or not len(xy):
            raise ValueError('Expected RGBA8 and nonempty pairs of coordinates')
        h,w,_=image.shape
        g.glActiveTexture(0x84C0)
        g.glTexImage2D(TEX,0,0x8058,w,h,0,RGBA,BYTE,image.ctypes.data)
        g.glGenerateMipmap(TEX)
        self.check()
        pieces=[]
        for i in range(0,len(xy),WIDTH):
            coords=xy[i:i+WIDTH]
            n=len(coords)
            g.glActiveTexture(0x84C1)
            g.glTexImage2D(TEX,0,0x8230,n,1,0,0x8227,0x1406,coords.ctypes.data)
            g.glViewport(0,0,n,ROWS)
            g.glDrawArrays(4,0,3)
            out=np.empty((ROWS,n,4),dtype=np.uint8)
            g.glReadPixels(0,0,n,ROWS,RGBA,BYTE,out.ctypes.data)
            self.check()
            pieces.append(out)
        return np.concatenate(pieces,axis=1)

    def close(self):
        self.e.eglMakeCurrent(self.d,None,None,None)
        self.e.eglDestroyContext(self.d,self.context)
        self.e.eglDestroySurface(self.d,self.surface)
        self.e.eglTerminate(self.d)


if __name__=='__main__':
    p=Probe()
    try:
        print(p.device)
        im=np.zeros((2048,2048,4),dtype='uint8')
        im[:,:1024,0]=255
        im[:,1024:,1]=255
        im[:,:,3]=255
        out=p.samples(im,[(1023.5/2048,.5),(1024.5/2048,.5)])
        if out[0].tolist()!=[[255,0,0,255],[0,255,0,255]] or out[2,0,1] not in (63,64):
            raise RuntimeError('Sampler calibration failed')
        print(out[:5])
    finally:
        p.close()
