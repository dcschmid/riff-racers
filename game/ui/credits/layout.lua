-- Bounded reading columns on the shared 1280 x 720 FIT canvas.
-- border: the canvas y of the panel's lower frame line (measured on the 1280 x 800 capture: y 668 on the screen = 92 here). A text line keeps 4 units
-- clear of it: note_y holds a note of up to two lines (25 apart), list_note_y the one line under the list counter (tests/credits_ui.lua).
return {x=82,w=616,top=440,pitch=25,visible=12,list_visible=6,slack=.98,border=92,note_y=138,list_counter_y=134,list_note_y=108,
    panel={x=52,y=317,w=686,h=466},rail={x=768,w=460,top=510,pitch=61}}
