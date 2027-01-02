-- What goes into json.decode, json.encode and sys.save. Everything is made up; no save of a player.
local M={}
-- A value as text that does not depend on the order of keys.
function M.show(v)
    local kind=type(v)
    if v==nil then return "nil" elseif kind=="number" then return v~=v and "nan" or string.format("%.17g",v)
    elseif kind=="string" then return '"'..v:gsub('"','\\"')..'"'
    elseif kind=="table" then
        local keys={};for k in pairs(v) do keys[#keys+1]={M.show(k),v[k]} end
        table.sort(keys,function(a,b) return a[1]<b[1] end)
        for i,k in ipairs(keys) do keys[i]=k[1].."="..M.show(k[2]) end
        return "{"..table.concat(keys,",").."}"
    elseif v==json.null then return "null" end
    return tostring(v)
end
local deep=function(n,a,b) return a:rep(n)..b:rep(n) end
M.decode={
    {"null","null"},{"null in an object",'{"a":null,"b":1}'},{"null in an array","[1,null,3]"},{"null at the end of an array","[1,2,null]"},{"only nulls","[null,null]"},
    {"true","true"},{"false","false"},{"words in capitals","[TRUE,False,NULL]"},{"empty object","{}"},{"empty array","[]"},{"empty ones inside",'{"a":{},"b":[],"c":[{},[]]}'},
    {"nested",'{"a":[1,{"b":[true,false,{"c":"d"}]}]}'},{"object with number names",'{"1":"a","2":"b"}'},{"empty name",'{"":1}'},{"same name twice",'{"a":1,"a":2}'},
    {"white space"," \t\r\n{ \"a\" : [ 1 , 2 ] } \n"},{"a byte order mark","\239\187\191{\"a\":1}"},
    {"umlauts and signs",'["äöüß","日本語","🎸","\\u00e4","\\u65e5","\\ud83c\\udfb8"]'},{"half of a pair",'["\\ud83c"]'},{"second half alone",'["\\udfb8"]'},{"pair with a wrong half",'["\\ud83c\\u0041"]'},
    {"zero sign",'["a\\u0000b"]'},{"zero byte",'["a\0b"]'},{"control sign as it is",'["a\1b\nc"]'},{"all short signs",'["\\"\\\\\\/\\b\\f\\n\\r\\t"]'},{"unknown sign",'["\\x41"]'},{"half a code",'["\\u12"]'},
    {"not UTF-8",'["\255\254\192\128"]'},{"cut off UTF-8",'["\226\130"]'},
    {"whole numbers","[0,-0,1,-1,42,2147483647,2147483648,4294967295,9007199254740991,9007199254740993,-9007199254740993,123456789012345678]"},
    {"parts","[0.1,0.5,-0.25,3.14159265358979,0.30000000000000004,1e-7,1E3,1e+2,1.5e-3,123.456e5]"},{"very large and small","[1e308,1.7976931348623157e308,5e-324,2.2250738585072014e-308,1e-400]"},
    {"too large","[1e400]"},{"too large, negative","[-1e400]"},{"zero in front","[007]"},{"plus in front","[+1]"},{"no digit before the point","[.5]"},{"no digit after the point","[1.]"},{"no exponent","[1e]"},{"minus alone","[-]"},
    {"hexadecimal","[0x10]"},{"hexadecimal with parts","[0x1.8p1]"},{"NaN","[NaN]"},{"Infinity","[Infinity]"},{"-Infinity","[-Infinity]"},{"inf","[inf]"},
    {"nothing",""},{"only white space","  "},{"comma at the end","[1,2,]"},{"comma at the end of an object",'{"a":1,}'},{"no comma","[1 2]"},{"two commas","[1,,2]"},{"no colon",'{"a" 1}'},{"name without quotes","{a:1}"},{"single quotes","{'a':1}"},
    {"something behind it","{} x"},{"two values","1 2"},{"a closing one too many","[1]]"},{"wrong closing one","[1}"},{"open array","[1,2"},{"open object",'{"a":1'},{"open text",'["abc'},{"cut off word","tru"},{"a comment","[1/*x*/]"},{"a word","hello"},{"undefined","undefined"},
    {"999 deep",deep(999,"[","]")},{"1000 deep",deep(1000,"[","]")},{"1001 deep",deep(1001,"[","]")},{"5000 deep",deep(5000,"[","]")},
}
function M.encode()
    local nan,inf=0/0,math.huge;local cycle={};cycle.a=cycle;local every={};for i=0,255 do every[#every+1]=string.char(i) end
    local hole={1,2};hole[4]=4;local sparse={};sparse[1]=1;sparse[50]=50;local some={};for i=1,20 do some[i]=i end;some[21+15]=1;local numbers={}
    for i,v in ipairs({0,-0,1,-1,.1,.2,1/3,2/3,-1/3,.5,1e-5,1e-7,123456.789,1e13,99999999999999,1e14,1e15,1e16,1e21,123456789012345,2^31,2^32,2^53,2^53+2,1e100,1.7976931348623157e308,5e-324,3.14159265358979,0.30000000000000004,100.5,1e14+.5,-12345.678901234567}) do numbers[i]=v end
    local function depth(n) local t={};for _=2,n do t={t} end;return t end
    return {
        {"nil",nil},{"true",true},{"false",false},{"null",json.null},{"null inside",{json.null,1}},{"text","abc"},{"empty text",""},{"all 256 signs",table.concat(every)},{"umlauts","äöüß 日本語 🎸"},
        {"numbers",numbers},{"NaN",nan},{"Infinity",inf},{"-Infinity",-inf},{"empty table",{}},{"empty table as array",{},{encode_empty_table_as_object=false}},{"empty ones inside",{{},{{}}}},{"empty ones inside as arrays",{{},{{}}},{encode_empty_table_as_object=false}},
        {"array",{1,"two",true}},{"array with a hole",hole},{"array with a large hole",sparse},{"array with a hole that is just too large",some},{"starts at 0",{[0]="a"}},{"starts at 2",{[2]="a"}},{"broken number as name",{[1.5]="a"}},{"negative number as name",{[-1]="a"}},
        {"numbers and names",{1,2,x=3},back=true},{"object",{a=1,b={c="d"},e={1,2}},back=true},{"true as name",{[true]=1}},{"a slash","a/b"},{"a loop",cycle},{"999 deep",depth(999)},{"1000 deep",depth(1000)},{"1001 deep",depth(1001)},
        {"vector",{vmath.vector3(1,2,3)}},{"hash",{hash("abc")}},
    }
end
-- The same tree for the same number in every engine: own random numbers, no math.random.
function M.tree(seed,saved)
    local state=seed*7919+17
    local function random(n) state=(state*1103515245+12345)%2147483648;return math.floor(state/65536)%n end
    local words={"fans","räder","日本","best lap","a/b",'say "hi"',"","line\nbreak","x","unlocks"}
    local function value(depth)
        local kind=random(depth>4 and 5 or 8)
        if kind==0 then return random(2)==1 elseif kind==1 then return random(100000)-50000 elseif kind==2 then return (random(20001)-10000)/1024
        elseif kind==3 then return words[random(#words)+1] elseif kind==4 then return saved and random(3)==0 and vmath.vector3(random(9),.5,-random(9)) or random(32768)*65536 end
        local t={}
        if kind==5 then for i=1,1+random(6) do t[i]=value(depth+1) end else for _=1,1+random(6) do t[words[random(#words)+1]..random(50)]=value(depth+1) end end
        return t
    end
    return {value=value(1),list={value(2),value(2)},number=seed}
end
function M.highlight()
    local clips={}
    for c=1,6 do
        local frames={}
        for f=1,150 do
            local karts={}
            for k=1,12 do local a={};for i=1,26 do a[i]=i==15 and "dry" or i==25 and "react_nod" or math.floor((c*31+f*7.13+k*3.7+i*.917)*997)%100000/1000 end;karts[k]=a end
            frames[f]={t=f/30,clock=f/30+c,k=karts,weather={enabled=true,haze=.25}}
        end
        clips[c]={kind="jump",score=70,time=c,driver=1,lap=1,frames=frames}
    end
    return {version=1,clips=clips}
end
return M
