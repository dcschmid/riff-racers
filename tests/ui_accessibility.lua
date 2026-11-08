-- Accessibility foundations of the shell: minimum text height token, reduced-motion timeline contract and preference.
local tokens=require "game.ui.common.tokens"
local motion=require "game.ui.common.motion"
local schema=require "game.core.preferences.schema"
local n=0
local function check(c,msg) n=n+1;assert(c,msg) end
local function near(a,b) return math.abs(a-b)<1e-9 end

-- Type scale: nothing the shell offers is smaller than the 18-unit minimum (18 px at the 1280-wide reference).
check(tokens.type.min==18,"minimum text height is 18")
for name,size in pairs(tokens.type) do check(size>=tokens.type.min,"type role "..name.." respects the minimum") end
check(tokens.space.button_h>=tokens.type.min*2,"a button is tall enough for its label")

-- Reduced motion: default off, windows collapse to a short linear fade, travel vanishes, and it can be turned back off.
check(motion.reduced==false,"motion starts unreduced")
check(near(motion.travel(40),40),"unreduced travel is unchanged")
local full=motion.seg(.1,0,.5,motion.outcubic)
check(near(full,motion.outcubic(.2)),"unreduced seg eases over the whole window")
motion.set_reduced(true)
check(motion.reduced==true and motion.travel(40)==0,"reduced travel is zero")
check(near(motion.seg(.04,0,.5,motion.outback),.5),"reduced seg is a linear fade over the short window")
check(motion.seg(.08,0,.5,motion.outback)==1 and motion.seg(5,0,.5)==1,"reduced seg finishes within the fade window")
check(motion.seg(-1,0,.5)==0,"reduced seg still waits for its start")
check(near(motion.seg(.01,0,.04),.25),"windows already shorter than the fade are untouched")
motion.set_reduced(nil);check(motion.reduced==false,"anything but true clears the flag")

-- Preference: lives in the accessibility category, off by default, boolean-only, round-trips through the profile.
local d=schema.by_id["accessibility.reduced_motion"]
check(d and d.category=="accessibility" and d.type=="toggle" and d.default==false,"reduced_motion toggle definition")
check(schema.get({},"accessibility.reduced_motion")==false,"default off")
local profile={}
schema.set(profile,"accessibility.reduced_motion",true)
check(schema.get(profile,"accessibility.reduced_motion")==true,"stored value reads back")
schema.set(profile,"accessibility.reduced_motion","yes")
check(schema.get(profile,"accessibility.reduced_motion")==false,"non-boolean values fall back to the default")
check(schema.sanitize({preferences={accessibility={reduced_motion=true}}}).accessibility.reduced_motion==true,"sanitize keeps a valid value")
print("UI ACCESSIBILITY PASS: "..n.." type-scale, reduced-motion and preference assertions")
