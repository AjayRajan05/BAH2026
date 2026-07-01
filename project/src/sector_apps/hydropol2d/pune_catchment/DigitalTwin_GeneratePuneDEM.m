function dem = DigitalTwin_GeneratePuneDEM(n_rows, n_cols)
%DIGITALTWIN_GENERATEPUNEDEM  V-tilted synthetic DEM for Pune Catchment pilot.
%
%   Generates a hillslope-channel-hillslope topography aligned with the
%   HydroPol2D Phase-1 v-tilted catchment concept, scaled to the incoming
%   rainfall grid dimensions.

    if nargin < 1 || isempty(n_rows)
        n_rows = 20;
    end
    if nargin < 2 || isempty(n_cols)
        n_cols = n_rows;
    end

    [y_grid, x_grid] = ndgrid( ...
        linspace(0, 1, n_rows), ...
        linspace(0, 1, n_cols));

    % Lateral tilt toward central channel (Pune Mula-Mutha corridor proxy)
    channel_axis = abs(x_grid - 0.5);
    lateral_tilt = 8.0 * channel_axis;

    % Longitudinal slope toward southern outlet
    longitudinal = 12.0 * (1.0 - y_grid);

    % Channel incision along centre strip
    channel_mask = channel_axis < 0.08;
    incision = 3.0 * channel_mask;

    dem = 850.0 + longitudinal + lateral_tilt - incision;
end
