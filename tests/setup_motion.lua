-- Setup safety and procedural surfaces; content/input rules are tested in setup_model/select_model.
local frame=require "game.ui.common.frame"
local T=require "game.ui.common.setup.tokens"
local select_layout=require "game.ui.track_select.layout"
local difficulty_layout=require "game.ui.difficulty.layout"
local surface=require "game.ui.main_menu.surface"
local pose=require "game.ui.showcase.pose"
local function inside(f,x,y,w,h)
    assert(x-w/2>=f.x0+24 and x+w/2<=f.x1-24,"setup horizontal safe area")
    assert(y-h/2>=f.y0+64 and y+h/2<=f.y1-24,"setup vertical safe area")
end
for _,size in ipairs({{1024,768},{1280,720},{1366,768},{1920,1080},{2560,1440},{1920,1200},{2560,1080}}) do
    local f=frame.compute(size[1],size[2]);local c=select_layout.card
    inside(f,c.x,c.y,c.w,c.h)
    inside(f,select_layout.col+select_layout.panel_w/2,323,select_layout.panel_w,230)
    inside(f,select_layout.rail_x,(select_layout.rail_top+select_layout.rail_bottom)/2,select_layout.rail_w,select_layout.rail_top-select_layout.rail_bottom)
    inside(f,select_layout.back.x+select_layout.back.w/2,select_layout.back.y,select_layout.back.w,select_layout.back.h)
    for _,y in ipairs({167,105}) do inside(f,select_layout.col+select_layout.panel_w/2,y,select_layout.panel_w,T.button_h) end
    local p=difficulty_layout.panel
    inside(f,p.x+p.w/2,p.y+p.h/2,p.w,p.h)
    for i=1,5 do
        local row=difficulty_layout.tiers
        inside(f,difficulty_layout.tier_x(i)+row.w/2,row.y,row.w,row.h)
    end
    local detail=difficulty_layout.detail
    inside(f,detail.x+detail.w/2,detail.y+detail.h/2,detail.w,detail.h)
    for name,b in pairs(difficulty_layout.actions) do
        if type(b)=="table" then inside(f,b.x+b.w/2,difficulty_layout.actions.y,b.w,difficulty_layout.actions.h) end
    end
    for _,b in pairs(difficulty_layout.buttons) do inside(f,b.x+b.w/2,difficulty_layout.bar_y,b.w,T.button_h) end
    inside(f,308,479,512,104);inside(f,308,357,512,104)
    assert(f.y0+T.footer-13>=f.y0+12,"help stays above the visible bottom")
end
for _,state in ipairs({"TRACK_SELECT","DIFFICULTY","ASSISTS"}) do
    assert(pose.menu_target({current=state})==1,"setup keeps the main-menu camera")
    assert(pose.menu_target({current=state,pause_ui=true})==0,"paused setup retains the race")
end
for _,options in ipairs({{h=96,edge=.58},{h=256,edge=.65},{h=288,frame=true,warm=true,cut=18}}) do
    local w,h,bytes=surface.build(options.frame,options)
    assert(#bytes==w*h*4,"setup surface buffer")
    for i=0,w*h-1 do
        local r,g,b,a=bytes:byte(i*4+1,i*4+4)
        assert(r<=a and g<=a and b<=a,"setup premultiplied alpha")
    end
    local centre=((math.floor(h/2)*w+math.floor(w/2))*4)+4
    assert(options.frame and bytes:byte(centre)==0 or not options.frame and bytes:byte(centre)>200,"frame centre transparency")
end
print("SETUP MOTION PASS: safe areas, stable camera and premultiplied clipped surfaces")
