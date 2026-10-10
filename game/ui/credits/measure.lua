-- Real label-font metrics; the cache lives only as long as the active reading pane.
local M={}
function M.new()
    local widths={}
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
