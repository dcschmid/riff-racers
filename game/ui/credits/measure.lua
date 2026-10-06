-- Defold adapter for the paginator's measure(text,size): widths come from the real label font (the same metrics
-- view.text_width uses), memoised per string because the book is measured once and a word repeats often.
local M={}
local widths={}
function M.new()
    local font=gui.get_font_resource(hash("label"))
    return function(text,size)
        local w=widths[text]
        if w==nil then
            w=resource.get_text_metrics(font,text).width
            widths[text]=w
        end
        return w*size/22
    end
end
return M
