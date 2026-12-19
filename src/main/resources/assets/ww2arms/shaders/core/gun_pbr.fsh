#version 150

uniform sampler2D Sampler0;   // albedo
uniform sampler2D Sampler2;   // vanilla lightmap
uniform sampler2D Sampler3;   // tangent-space normal (rgb) + cavity AO (a)
uniform sampler2D Sampler4;   // metalness (r), roughness (g)

uniform vec3 SunDir;          // towards the light, eye space
uniform vec3 SunColor;
uniform vec3 UpView;          // world up, eye space
uniform vec3 SkyZenith;
uniform vec3 SkyHorizon;

in vec3 vPos;
in vec3 vNormal;
in vec4 vTangent;
in vec2 vUV;
in vec2 vLight;

out vec4 fragColor;

const float PI = 3.14159265;

vec3 toLinear(vec3 c) { return pow(c, vec3(2.2)); }

float distributionGGX(float NoH, float a) {
    float a2 = a * a;
    float d = NoH * NoH * (a2 - 1.0) + 1.0;
    return a2 / (PI * d * d);
}

float visibility(float NoV, float NoL, float a) {
    float k = a * 0.5;
    return 0.25 / ((NoV * (1.0 - k) + k) * (NoL * (1.0 - k) + k));
}

vec3 environment(vec3 dir, float rough) {
    float up = dot(dir, UpView);
    vec3 horizon = toLinear(SkyHorizon);
    vec3 sky = mix(horizon, toLinear(SkyZenith), smoothstep(0.0, 0.85, up));
    vec3 ground = horizon * 0.20;
    vec3 c = mix(ground, sky, smoothstep(-0.12, 0.08, up));
    float sunAmount = pow(max(dot(dir, SunDir), 0.0), mix(600.0, 6.0, rough)) * (1.0 - rough);
    c += SunColor * sunAmount * 4.0;
    vec3 avg = mix(ground, sky, 0.55);
    return mix(c, avg, rough * rough);
}

void main() {
    vec4 albedoSample = texture(Sampler0, vUV);
    if (albedoSample.a < 0.1) {
        discard;
    }
    // muzzle flash and other emissive parts use full-bright light
    if (vLight.x > 238.0 && vLight.y > 238.0) {
        fragColor = vec4(albedoSample.rgb, 1.0);
        return;
    }

    vec3 albedo = toLinear(albedoSample.rgb);
    vec4 nm = texture(Sampler3, vUV);
    vec2 ms = texture(Sampler4, vUV).rg;
    float metal = ms.r;
    float rough = clamp(ms.g, 0.06, 1.0);
    float ao = nm.a;

    vec3 N = normalize(vNormal);
    vec3 T = vTangent.xyz - N * dot(N, vTangent.xyz);
    T = normalize(T);
    vec3 B = cross(N, T) * vTangent.w;
    vec3 tn = nm.xyz * 2.0 - 1.0;
    vec3 Nm = normalize(T * tn.x + B * tn.y + N * tn.z);

    vec2 lm = clamp(vLight / 256.0, vec2(0.5 / 16.0), vec2(15.5 / 16.0));
    vec3 light = toLinear(texture(Sampler2, lm).rgb);
    float skyLight = lm.y;
    float sunVis = smoothstep(0.62, 0.95, skyLight);

    vec3 V = normalize(-vPos);
    float NoV = max(dot(Nm, V), 0.02);
    float NoL = max(dot(Nm, SunDir), 0.0);
    float a = rough * rough;
    // metals: reflectance derived from the (deliberately dark) albedo texture
    vec3 F0 = mix(vec3(0.04), pow(albedoSample.rgb, vec3(0.85)), metal);
    vec3 diffuseColor = albedo * (1.0 - metal);

    // direct sun (outdoors only)
    vec3 H = normalize(SunDir + V);
    float NoH = max(dot(Nm, H), 0.0);
    float VoH = max(dot(V, H), 0.0);
    vec3 F = F0 + (1.0 - F0) * pow(1.0 - VoH, 5.0);
    vec3 direct = SunColor * sunVis * NoL;
    vec3 specDirect = direct * distributionGGX(NoH, a) * visibility(NoV, max(NoL, 0.02), a) * F;
    vec3 diffDirect = direct * diffuseColor / PI;

    // ambient: vanilla light level, shaped by the sky hemisphere
    float hemi = 0.5 + 0.5 * dot(Nm, UpView);
    vec3 ambient = light * (0.55 + 0.45 * hemi);
    vec3 diffAmbient = ambient * diffuseColor;

    // image based reflection of the sky, scaled by how much light reaches here
    vec3 R = reflect(-V, Nm);
    vec3 Fenv = F0 + (max(vec3(1.0 - rough), F0) - F0) * pow(1.0 - NoV, 5.0);
    vec3 envSpec = environment(R, rough) * light * Fenv;

    vec3 col = (diffAmbient + diffDirect * PI * 0.9) * ao + (specDirect * PI * 0.5 + envSpec * 0.8) * mix(1.0, ao, 0.6);
    col = col / (1.0 + 0.12 * col);
    fragColor = vec4(pow(max(col, vec3(0.0)), vec3(1.0 / 2.2)), 1.0);
}
