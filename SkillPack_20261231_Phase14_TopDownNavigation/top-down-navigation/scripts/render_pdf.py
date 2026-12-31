"""Render the static SVG sheets to a vector PDF via system librsvg + cairo."""
from pathlib import Path
import ctypes as C
import ctypes.util as util
import sys

def render(paths,out):
    def lib(name):return C.CDLL(util.find_library(name))
    svg=lib('rsvg-2');ca=lib('cairo');go=lib('gobject-2.0')
    ptr=C.c_void_p;num=C.c_double;integer=C.c_int;st=C.c_char_p
    def function(mod,name,res,*types):
        f=getattr(mod,name);f.argtypes=types;f.restype=res;return f
    surface=function(ca,"cairo_pdf_surface_create",ptr,st,num,num)(str(out).encode(),1080,720)
    if not surface:raise ValueError("cairo surface")
    if hasattr(ca,"cairo_pdf_surface_set_metadata"):
        setmeta=function(ca,"cairo_pdf_surface_set_metadata",None,ptr,integer,st)
        setmeta(surface,0,"潮汐档案馆 · 俯视角导航验证".encode())
        setmeta(surface,2,"上游 Recast / Detour v1.6.0 的原生导航实验".encode())
        setmeta(surface,5,b"2026-12-31T00:00:00Z")
        setmeta(surface,6,b"2026-12-31T00:00:00Z")
    ctx=function(ca,'cairo_create',ptr,ptr)(surface)
    function(ca,"cairo_scale",None,ptr,num,num)(ctx,.75,.75)
    for path in paths:
        data=path.read_bytes()
        hand=function(svg,'rsvg_handle_new_from_data',ptr,st,C.c_size_t,ptr)(data,len(data),None)
        if not hand:raise ValueError(f"invalid SVG {path}")
        ok=function(svg,'rsvg_handle_render_cairo',integer,ptr,ptr)(hand,ctx)
        if not ok:raise ValueError(path)
        function(ca,'cairo_show_page',None,ptr)(ctx)
        function(go,'g_object_unref',None,ptr)(hand)
    function(ca,'cairo_destroy',None,ptr)(ctx)
    function(ca,'cairo_surface_finish',None,ptr)(surface)
    status=function(ca,"cairo_surface_status",integer,ptr)(surface)
    function(ca,'cairo_surface_destroy',None,ptr)(surface)
    if status:raise ValueError(status)

if __name__=="__main__":
    paths=sorted(Path(sys.argv[1]).glob("*.svg"));dst=Path(sys.argv[2])
    if not paths or dst.exists():raise ValueError("Need SVG input and a fresh PDF path")
    render(paths,dst)

