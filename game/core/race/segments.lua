-- Equal gate groups of a lap, for comparing one driver's pace with another's (development evidence; no gameplay reads it).
-- A lap has #track.checkpoints gate crossings (the race starts behind gate 1 and crosses it again to finish a lap); segment n of N spans the crossings
-- floor((n-1)*G/N) .. floor(n*G/N) of the lap, so the segments add up to the lap time.
local M={}
-- Mean time of each segment over the driver's laps (the first lap, which starts from the grid, is skipped), laps listed in `skip` excluded.
function M.mean(driver,gates,count,skip)
    local out={}
    if gates<count then return out end
    for n=1,count do out[n]=0 end
    local counted=0
    for lap=2,driver.laps do
        if not (skip and skip[lap]) then
            counted=counted+1
            for n=1,count do
                local a=(lap-1)*gates+math.floor((n-1)*gates/count)
                local b=(lap-1)*gates+math.floor(n*gates/count)
                out[n]=out[n]+((driver.gate_times[b] or 0)-(driver.gate_times[a] or 0))
            end
        end
    end
    for n=1,count do out[n]=counted>0 and out[n]/counted or 0 end
    return out
end
return M
