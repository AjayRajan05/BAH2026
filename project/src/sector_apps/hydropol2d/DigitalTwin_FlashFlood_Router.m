function flood_depth = DigitalTwin_FlashFlood_Router(rainfall_matrix)
%DIGITALTWIN_FLASHFLOOD_ROUTER  Legacy entry — delegates to Phase-B physics router.
    result = DigitalTwin_PhysicsRouter(rainfall_matrix);
    flood_depth = result.flood_depth_m;
end
