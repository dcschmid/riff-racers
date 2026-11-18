-- Text widths from the shipped Lato files, for tests that must know whether a string fits its column without an engine (Lua 5.3+: string.unpack).
-- Advance widths come from the hmtx table, code points map through the cmap (format 4); there is no kerning and no outline, which is how the engine's own
-- resource.get_text_metrics reports an SDF font (checked against measured engine widths in tests/ui_text_fit.lua). `measure(font)(text,size)` returns the width in
-- canvas units of `text` drawn at `size` canvas units, the same convention as credits/measure.lua.
local M={}
local FILES={label="game/ui/fonts/Lato-Bold.ttf",display="game/ui/fonts/Lato-BlackItalic.ttf"}
local cache={}
local function load(path)
    local f=assert(io.open(path,"rb"));local data=f:read("a");f:close()
    local count=string.unpack(">I2",data,5)
    local tables={}
    for i=0,count-1 do
        local tag,_,offset,length=string.unpack(">c4I4I4I4",data,13+16*i)
        tables[tag]={offset=offset+1,length=length}
    end
    local upem=string.unpack(">I2",data,tables.head.offset+18)
    local metrics=string.unpack(">I2",data,tables.hhea.offset+34)
    local advances={}
    for i=0,metrics-1 do advances[i]=string.unpack(">I2",data,tables.hmtx.offset+4*i) end
    -- cmap: first Windows Unicode BMP subtable (platform 3, encoding 1), format 4
    local cmap=tables.cmap.offset
    local subtables=string.unpack(">I2",data,cmap+2)
    local base
    for i=0,subtables-1 do
        local platform,encoding,offset=string.unpack(">I2I2I4",data,cmap+4+8*i)
        if platform==3 and encoding==1 then base=cmap+offset;break end
    end
    assert(base and string.unpack(">I2",data,base)==4,"no format 4 cmap")
    local segs=string.unpack(">I2",data,base+6)//2
    local ends,starts,deltas,ranges={}, {}, {}, {}
    local p=base+14
    for i=1,segs do ends[i]=string.unpack(">I2",data,p);p=p+2 end
    p=p+2
    for i=1,segs do starts[i]=string.unpack(">I2",data,p);p=p+2 end
    for i=1,segs do deltas[i]=string.unpack(">i2",data,p);p=p+2 end
    local range_at=p
    for i=1,segs do ranges[i]=string.unpack(">I2",data,p);p=p+2 end
    local function glyph(code)
        for i=1,segs do
            if code<=ends[i] then
                if code<starts[i] then return 0 end
                if ranges[i]==0 then return (code+deltas[i])%65536 end
                local at=range_at+2*(i-1)+ranges[i]+2*(code-starts[i])
                local g=string.unpack(">I2",data,at)
                return g==0 and 0 or (g+deltas[i])%65536
            end
        end
        return 0
    end
    return {upem=upem,advance=function(code)
        local g=glyph(code)
        return advances[math.min(g,metrics-1)]
    end}
end
local function font(name)
    cache[name]=cache[name] or load(assert(FILES[name]))
    return cache[name]
end
-- Width of `text` in em units of the font.
function M.em(name,text)
    local f=font(name)
    local sum=0
    for _,code in utf8.codes(text) do sum=sum+f.advance(code) end
    return sum/f.upem
end
-- measure(text,size) -> canvas units, for credits/wrap.lua and layout.clamp.
function M.measure(name)
    return function(text,size) return M.em(name,text)*size end
end
return M
