local M = {}
function M.new() return {listeners={}} end
function M.on(bus, event, callback)
    bus.listeners[event] = bus.listeners[event] or {}
    table.insert(bus.listeners[event],callback)
end
function M.emit(bus, event, data)
    for _, callback in ipairs(bus.listeners[event] or {}) do callback(data or {}) end
end
-- Each race owns a bus. Restart discards listeners with the old race instance.
return M
