-- New game to free movement in the bedroom, the same key times as mk_checkpoint_bedroom.lua (run by
-- tools/player_art/tests/scripts_cfru.lua, PA_BOOT)
return function(L, K)
    local tap = {}
    for f = 40, 2680, 20 do tap[f] = 5 end
    for _, f in ipairs({3000, 3400}) do tap[f] = 10 end
    for f = 3600, 5500, 100 do tap[f] = 10 end
    local t0, up = L.frame, 0
    while L.frame - t0 < 8000 do
        local f = L.frame - t0
        if tap[f] then emu:addKey(K.A); up = f + tap[f] end
        if f == up then emu:clearKey(K.A) end
        L.wait(1)
    end
end
