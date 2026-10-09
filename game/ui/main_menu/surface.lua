-- Two small code-drawn HUD surfaces, shared by all six native buttons.
-- Premultiplied RGBA, guarded edges, clipped corners; no imported art or shader.
local M={ready=false,names={idle="riff_menu_idle",active="riff_menu_active"}}
local function clamp(x) return math.max(0,math.min(1,x)) end
local function smooth(x) x=clamp(x);return x*x*(3-2*x) end
function M.build(active,opts)
    opts=opts or {}
    local w,h=opts.w or 512,opts.h or 64
    local cut=opts.cut or 16
    local bytes={}
    for y=0,h-1 do for x=0,w-1 do
        local u,v=x/(w-1),y/(h-1)
        -- Upper-left and lower-right cuts (the opposite corners stay square).
        local edge=math.min(x-2,w-3-x,y-2,h-3-y,(x+h-y-cut)*.707,(w-x+y-cut)*.707)
        local coverage=clamp(edge+.5)
        local border=(1-smooth((edge-1)/1.3))*coverage
        local mix=smooth(u)
        local c={.04+(1-.04)*mix,.85+(.06-.85)*mix,1+(.65-1)*mix}
        if opts.warm then c={1,.48+(.06-.48)*mix,.08+(.65-.08)*mix} end
        if opts.color then c=opts.color end
        local alpha=coverage*(active and .97 or .87)
        local r,g,b=.018,.025,.067
        if active then
            local wash=(.14+.14*(1-u)+.025*math.sin((x+y)*.11))*(opts.wash or 1)
            r=r+c[1]*wash;g=g+c[2]*wash;b=b+c[3]*wash
        end
        local dots=x%9<1 and y%9<1 and u>.63 and .065 or 0
        r=r+dots*.4;g=g+dots*.7;b=b+dots
        local strength=opts.edge or (active and .95 or .28)
        r=r*(1-border)+c[1]*border*strength
        g=g*(1-border)+c[2]*border*strength
        b=b*(1-border)+c[3]*border*strength
        -- One short cyan shoulder and a magenta finish; stronger on the active surface.
        if edge>1 and edge<5 and ((x<22 and y>h-23) or (x>w-24 and y<22)) then
            r,g,b=c[1]*(active and 1 or .7),c[2]*(active and 1 or .7),c[3]*(active and 1 or .7)
        end
        -- Preview overlay masks the clipped corners and leaves the image interior transparent.
        if opts.frame then
            alpha=clamp(1-coverage+border)
            r,g,b=.018*(1-border)+c[1]*border,.025*(1-border)+c[2]*border,.067*(1-border)+c[3]*border
        end
        bytes[#bytes+1]=string.char(math.floor(clamp(r)*alpha*255+.5),math.floor(clamp(g)*alpha*255+.5),
            math.floor(clamp(b)*alpha*255+.5),math.floor(alpha*255+.5))
    end end
    return w,h,table.concat(bytes)
end
function M.ensure()
    if M.ready then return end
    for _,kind in ipairs({"idle","active"}) do
        local w,h,bytes=M.build(kind=="active")
        local ok,code=gui.new_texture(M.names[kind],w,h,"rgba",bytes)
        assert(ok or code==gui.RESULT_TEXTURE_ALREADY_EXISTS,"Main-menu surface unavailable")
    end
    M.ready=true
end
function M.apply(node,kind) gui.set_texture(node,M.names[kind]) end
return M
