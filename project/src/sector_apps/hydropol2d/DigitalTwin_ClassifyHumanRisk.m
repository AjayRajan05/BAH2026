function [class_codes, class_grid] = DigitalTwin_ClassifyHumanRisk(depth_m, velocity_m_s, slope_deg)
%DIGITALTWIN_CLASSIFYHUMANRISK  Native Human_risk flag=3 classifier wrapper.
%
%   Uses validated P1-HR-001 parameters and maps HydroPol2D numeric classes:
%     0 → STABLE, 1 → SLIDING, 2 → TOPPLING, 3 → DROWNING

    if nargin < 3 || isempty(slope_deg)
        slope_deg = 10.0;
    end

    % P1-HR-001 validated adult reference parameters
    ro = 1000.0;
    g = 9.81;
    mu = 0.6;
    cd = 1.0;
    mass_kg = 75.0;
    height_m = 1.75;
    body_width_m = 0.35;
    body_depth_m = 0.20;

    numeric_map = Human_risk(3, velocity_m_s, depth_m, ro, g, mu, cd, slope_deg, ...
        mass_kg, height_m, body_width_m, body_depth_m);

    class_codes = numeric_map;
    class_grid = cell(size(numeric_map));

    labels = {'STABLE', 'SLIDING', 'TOPPLING', 'DROWNING'};
    for k = 0:3
        class_grid(numeric_map == k) = {labels{k + 1}};
    end
end
