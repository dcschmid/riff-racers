-- Geometry, type scale and palette for the Credits reader (1280 x 720 canvas, y up). Pure data: the paginator
-- measures text against these widths, the page builder draws with the same numbers.
local L={
    -- Reading panel (left) and the content frame inside it. Offsets are measured downward from `top`.
    panel={x=70,y=85,w=700,h=463},
    x=96,w=648,top=504,H=400,
    head_y=528,rule_y=514,
    -- Right rail.
    rail={x=806,w=430},
    keep=.75,            -- a framed entry up to this share of a page is never split
    slack=.98,           -- text must fit within this share of its column (font metrics are not exact)
    block_gap=14,        -- space above a framed entry
    pad_top=12,pad_bottom=10,pad_x=16,
    label_w=118,value_dx=130,
    bar_w=3,
}
-- size / line pitch per kind of text
L.type={
    head1={size=28,pitch=40},head2={size=20,pitch=30},head3={size=19,pitch=26},
    kick={size=14,pitch=20},title={size=22,pitch=28},label={size=15,pitch=22},
    value={size=18,pitch=24},second={size=16,pitch=22},item={size=16,pitch=21},
    para={size=18,pitch=26},legal={size=17,pitch=24},legal_h={size=17,pitch=28},
    date={size=15,pitch=22},cont={size=14,pitch=20},
}
L.color={
    panel={.035,.045,.085,.93},card={.06,.075,.125,.95},
    white={.95,.96,1,1},second={.78,.82,.92,1},label={.56,.66,.84,1},
}
-- Which palette entry draws each tone (accent is the shell accent, supplied by the page builder).
L.tone={head1="white",head2="accent",head3="white",kick="label",title="white",label="label",value="white",
    second="second",item="second",para="second",legal="second",legal_h="accent",date="label",cont="label"}
return L
