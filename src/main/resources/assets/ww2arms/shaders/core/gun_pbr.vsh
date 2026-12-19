#version 150

in vec3 Position;
in vec4 Color;      // tangent in rgb (0..1 -> -1..1), handedness in a
in vec2 UV0;
in ivec2 UV1;
in ivec2 UV2;
in vec3 Normal;

uniform mat4 ModelViewMat;
uniform mat4 ProjMat;

out vec3 vPos;
out vec3 vNormal;
out vec4 vTangent;
out vec2 vUV;
out vec2 vLight;

void main() {
    vec4 eye = ModelViewMat * vec4(Position, 1.0);
    gl_Position = ProjMat * eye;
    mat3 m = mat3(ModelViewMat);
    vPos = eye.xyz;
    vNormal = m * Normal;
    vTangent = vec4(m * (Color.rgb * 2.0 - 1.0), Color.a * 2.0 - 1.0);
    vUV = UV0;
    vLight = vec2(UV2);
}
