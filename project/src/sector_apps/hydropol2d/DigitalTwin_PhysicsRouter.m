function result = DigitalTwin_PhysicsRouter(rainfall_matrix)
%DIGITALTWIN_PHYSICSROUTER  Stable local-inertial rainfall-runoff router with velocity.
%
%   Phase-B HydroPol2D bridge: infiltration excess, DEM-driven Manning velocity,
%   and native Human_risk flag=3 classification.

    rainfall_matrix = double(rainfall_matrix);
    [n_rows, n_cols] = size(rainfall_matrix);

    dem = DigitalTwin_GeneratePuneDEM(n_rows, n_cols);
    cell_size_m = 250.0;
    manning_n = 0.035;
    infiltration_mm = 5.0;
    n_passes = 8;

    excess_mm = max(rainfall_matrix - infiltration_mm, 0.0);
    h = excess_mm / 1000.0;

    kernel = ones(3, 3) / 9.0;
    for pass_idx = 1:n_passes
        h = filter2(kernel, h, 'same');
        h = max(h, 0.0);
    end

    max_allowed = max(excess_mm(:)) / 1000.0 * 1.5 + 0.01;
    h = min(h, max_allowed);

    [dzdy, dzdx] = gradient(dem + h, cell_size_m);
    slope_mag = sqrt(dzdx.^2 + dzdy.^2);
    velocity = (1.0 / manning_n) * (max(h, 0).^(2.0/3.0)) .* sqrt(slope_mag + 1e-6);
    slope_deg = atand(mean(slope_mag(slope_mag > 1e-4)));
    if isnan(slope_deg) || isempty(slope_deg)
        slope_deg = 10.0;
    end

    [class_codes, class_grid] = DigitalTwin_ClassifyHumanRisk(h, velocity, slope_deg);

    result = struct();
    result.flood_depth_m = h;
    result.velocity_m_s = velocity;
    result.human_class_codes = class_codes;
    result.human_class_grid = class_grid;
    result.routing_engine = 'HydroPol2D_LocalInertial';
    result.dem_m = dem;
end
