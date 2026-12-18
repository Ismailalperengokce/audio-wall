VERTEX_SHADER = """
#version 330 core
in vec2 in_pos;
out vec2 v_uv;

void main() {
    v_uv = in_pos * 0.5 + 0.5;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
"""

FRAGMENT_SHADER = """
#version 330 core
in vec2 v_uv;
out vec4 fragColor;

uniform vec2 u_resolution;
uniform float u_time;
uniform float u_bass;
uniform float u_mid;
uniform float u_high;
uniform vec3 u_color1;
uniform vec3 u_color2;
uniform vec3 u_color3;
uniform int u_transparent;
uniform float u_base_width;
uniform float u_bass_width;
uniform float u_intensity;

float smin(float a, float b, float k) {
    float h = max(k - abs(a - b), 0.0) / k;
    return min(a, b) - h * h * k * 0.25;
}

void main() {
    vec2 res = max(u_resolution, vec2(1.0));
    float min_dim = min(res.x, res.y);
    vec2 px = v_uv * res;

    float d_left = px.x / min_dim;
    float d_right = (res.x - px.x) / min_dim;
    float d_bottom = px.y / min_dim;
    float d_top = (res.y - px.y) / min_dim;
    float edge_d = max(smin(smin(d_left, d_right, 0.08), smin(d_bottom, d_top, 0.08), 0.08), 0.0);

    vec2 centered = (v_uv - 0.5) * (res / min_dim);
    float angle = atan(centered.y, centered.x);
    float t = u_time;

    float wave1 = sin(angle * 4.0 + t * 1.45) * 0.5 + 0.5;
    float wave2 = cos(angle * 7.0 - t * 2.15 + u_bass * 1.4) * 0.5 + 0.5;
    float shimmer = sin(angle * 22.0 + t * 7.8) * 0.5 + 0.5;

    float wave_offset = ((wave1 - 0.5) * 0.028 + (wave2 - 0.5) * 0.016) * (0.35 + u_mid * 1.6);
    float shimmer_offset = (shimmer - 0.5) * 0.010 * u_high;

    float width = clamp(u_base_width + u_bass_width * u_bass + wave_offset + shimmer_offset, 0.012, 0.35);

    float core = 1.0 - smoothstep(0.0, max(width * 0.28, 0.008), edge_d);
    float halo = 1.0 - smoothstep(0.0, width, edge_d);
    halo = halo * halo;

    float phase = fract((angle / 6.2831853) + 0.5 + t * 0.045);
    vec3 grad;
    if (phase < 0.3333) {
        grad = mix(u_color1, u_color2, smoothstep(0.0, 0.3333, phase));
    } else if (phase < 0.6666) {
        grad = mix(u_color2, u_color3, smoothstep(0.3333, 0.6666, phase));
    } else {
        grad = mix(u_color3, u_color1, smoothstep(0.6666, 1.0, phase));
    }

    float intensity_scale = max(u_intensity, 0.1);

    if (u_transparent == 1) {
        float white_mix = clamp(core * core * (0.06 + 0.20 * u_bass + 0.16 * u_high * shimmer), 0.0, 0.38);
        vec3 pure_col = mix(grad, vec3(1.0), white_mix);
        float alpha = clamp(
            (halo * (0.32 + 0.66 * u_bass) + core * (0.34 + 0.54 * u_bass + 0.24 * u_high * shimmer)) * intensity_scale,
            0.0,
            0.94
        );
        fragColor = vec4(pure_col * alpha, alpha);
    } else {
        float intensity = ((0.32 + 0.95 * u_bass) * halo
                         + (0.24 + 0.65 * u_bass + 0.42 * u_high * shimmer) * core) * intensity_scale;
        vec3 edge_rgb = grad * intensity
                      + vec3(1.0) * (core * core * (0.06 + 0.22 * u_bass + 0.16 * u_high * shimmer) * intensity_scale);

        float radial = clamp(length(centered) / 1.15, 0.0, 1.0);
        vec3 bg = vec3(0.02, 0.02, 0.035)
                + mix(u_color1, u_color2, radial) * (0.04 + 0.075 * u_bass) * radial;
        fragColor = vec4(clamp(bg + edge_rgb, 0.0, 1.0), 1.0);
    }
}
"""
