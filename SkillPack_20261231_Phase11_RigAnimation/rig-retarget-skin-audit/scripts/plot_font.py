"""Prepare a temporary TrueType subset of locally installed Noto CJK SC for Matplotlib.
No fonts are downloaded. The original files are never changed. Embed only in chart PDFs.
"""
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

def chart_fonts(cache,source):
    cache=Path(cache);cache.mkdir(exist_ok=True,parents=True)
    paths=[]
    for style in ('Regular','Bold'):
        path=Path('/usr/share/fonts/opentype/noto')/('NotoSansCJK-'+style+'.ttc')
        if not path.exists(): return []
        font=TTFont(path,fontNumber=2)
        if font['OS/2'].fsType!=0 or font['name'].getDebugName(1)!='Noto Sans CJK SC':
            raise RuntimeError('Expected local Noto CJK SC face')
        subset=cache/('P11Chart-'+style+'.ttf')
        cmap=font.getBestCmap()
        used={ord(c) for c in source}|set(range(32,127))|{0x2212,0x00A0,0x0301,0x2013,0x2014,0xb0,0xb7}
        codes={c:cmap[c] for c in sorted(used) if c in cmap}
        order=['.notdef']+sorted(set(codes.values())-{'.notdef'})
        gs=font.getGlyphSet()
        em=font['head'].unitsPerEm
        glyphs={}
        for key in order:
            pen=TTGlyphPen(None)
            q=Cu2QuPen(pen,max_err=em/2000.,reverse_direction=True)
            gs[key].draw(q)
            glyphs[key]=pen.glyph()
        b=FontBuilder(em,isTTF=True)
        b.setupGlyphOrder(order);b.setupCharacterMap(codes)
        b.setupGlyf(glyphs); b.setupHorizontalMetrics({k:font['hmtx'].metrics[k] for k in order})
        b.setupHorizontalHeader(ascent=font['hhea'].ascent,descent=font['hhea'].descent)
        info={'familyName':'P11 Chart','styleName':style,'fullName':'P11 Chart '+style,
              'uniqueFontIdentifier':'P11Chart-'+style,'psName':'P11Chart-'+style,
              'version':'Version 1.0','copyright':font['name'].getDebugName(0) or '',
              'licenseDescription':font['name'].getDebugName(13) or 'SIL Open Font License 1.1',
              'licenseInfoURL':font['name'].getDebugName(14) or 'https://openfontlicense.org/'}
        b.setupNameTable(info)
        os2=font['OS/2']
        b.setupOS2(sTypoAscender=os2.sTypoAscender,sTypoDescender=os2.sTypoDescender,usWeightClass=os2.usWeightClass,
                   usWinAscent=os2.usWinAscent,usWinDescent=os2.usWinDescent,fsType=0)
        b.setupPost();b.setupMaxp();b.save(subset)
        paths.append(subset)
    return paths
