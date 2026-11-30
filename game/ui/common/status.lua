-- Presentation of existing owner flags only. No timers, storage, event bus or input ownership.
local M={}
function M.device_error(error)
    return error and "UNMAPPED INPUT DEVICE / SETTINGS > CONTROLS" or nil
end
function M.save(store,recent)
    if store.read_only then
        -- ALPHA-15: the reason, in plain words (profile.protection); settings still change for this session, nothing is written
        local p=store.protection and store.protection()
        return "PROFILE PROTECTED",p and p.line or "Changes work for this session.","warning",false
    end
    if store.pending then return "NOT SAVED","Changes apply now. You can retry saving.","warning",true end
    if recent then return "SAVED","Your settings have been saved.","normal",false end
    return "SAVES AUTOMATICALLY","Each option shows when it takes effect.","normal",false
end
return M
