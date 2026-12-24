// SPDX-License-Identifier: GPL-2.0-or-later
// Parry Visualizer: a gem over the enemy you are locked on to. Orange-red: a shot would not parry now. Blue-green: it would.
// parry_trainer.addon64 sets ParryState = (screen x, y, state): state 0 = no gem, 1 = orange-red, 2 = blue-green.

uniform float3 ParryState < ui_label = "Set by the add-on"; ui_type = "drag"; ui_min = 0.0; ui_max = 2.0; > = float3(0.0, 0.0, 0.0);
uniform float GemHeight <
    ui_label = "Height above the lock-on point (m)"; ui_type = "drag"; ui_min = -1.0; ui_max = 3.0; ui_step = 0.01;
> = 0.75;
uniform float GemSize < ui_label = "Gem size (px at 1080p)"; ui_type = "drag"; ui_min = 8.0; ui_max = 240.0; ui_step = 0.5; > = 90.0;
uniform float FrameTimer < source = "timer"; >;

texture PT_BackBufferTex : COLOR;
sampler PT_BackBuffer { Texture = PT_BackBufferTex; };

void PT_VS(in uint id : SV_VertexID, out float4 position : SV_Position, out float2 texcoord : TEXCOORD)
{
    texcoord.x = (id == 2) ? 2.0 : 0.0;
    texcoord.y = (id == 1) ? 2.0 : 0.0;
    position = float4(texcoord * float2(2.0, -2.0) + float2(-1.0, 1.0), 0.0, 1.0);
}

float PT_Rand(float n) { return frac(sin(n * 12.9898 + 4.1414) * 43758.5453); }

// The faceted gem: a tall rhombus (crown shorter than the pavilion, a cut stone stood on its point) cut into a
// flat table and two rings of 12 facets, each lit by its angle to the light (upper left) and a touch brighter or
// darker than its neighbours; thin seams, a dark rim, a glint with a twinkling star, and a short soft aura.
// p: pixels (at 1080p) from the gem's centre, y down. open: blue-green (open to a stagger), else orange-red.
float3 PT_Gem(float3 c, float2 p, bool open)
{
    float H = GemSize * 0.5;
    float W = H * 0.42;
    float gy = -H * 0.18;
    float top = H + gy, bottom = H - gy;
    float2 q = float2(p.x, p.y - gy);
    float2 n = float2(q.x / W, q.y < 0.0 ? q.y / top : q.y / bottom);
    float k = abs(n.x) + abs(n.y);                           // 1 on the outline
    float pk = 1.0 / W;
    float inside = 1.0 - smoothstep(1.0 - pk, 1.0, k);
    float rim = 1.0 - smoothstep(1.0 + pk * 1.2, 1.0 + pk * 2.8, k);
    float3 base = open ? float3(0.10, 0.92, 0.85) : float3(1.0, 0.36, 0.08);
    float3 deep = open ? float3(0.00, 0.18, 0.22) : float3(0.30, 0.04, 0.01);
    float S = 12.0;
    float ang = atan2(n.y, n.x);
    float fs = (ang + 3.14159265) / 6.2831853 * S;
    float fid = floor(fs), ff = fs - fid;
    float mid = (fid + 0.5) / S * 6.2831853 - 3.14159265;
    float2 L = float2(-0.6, -0.8);
    float ring = k < 0.36 ? 0.0 : (k < 0.68 ? 1.0 : 2.0);
    float shade = 0.52 + 0.42 * dot(float2(cos(mid), sin(mid)), L) * (ring == 1.0 ? 0.8 : 1.0)
                + (PT_Rand(fid + ring * 31.0) - 0.5) * 0.2 - (ring == 2.0 ? 0.07 : 0.0);
    if (ring == 0.0)
        shade = 0.9 + 0.05 * sin(FrameTimer * 0.002);       // the table
    float3 col = lerp(deep, base, saturate(shade));
    col += base * pow(saturate(shade), 4.0) * 0.45;
    float r = length(q);
    float sseam = ring == 0.0 ? 0.0 : 1.0 - smoothstep(0.35, 1.0, min(ff, 1.0 - ff) * (6.2831853 / S) * r);
    float rseam = max(1.0 - smoothstep(0.3, 1.0, abs(k - 0.36) * W), 1.0 - smoothstep(0.3, 1.0, abs(k - 0.68) * W));
    float seam = max(sseam, rseam);
    col = lerp(col, deep * 0.5, seam * 0.45 * inside);
    col = lerp(col, float3(1.0, 1.0, 1.0), seam * 0.10 * inside * step(0.7, shade));   // lit edges catch light
    float2 g = q - float2(-W * 0.30, -top * 0.50);
    float glint = exp(-dot(g, g) / (W * W * 0.03));
    float tw = 0.6 + 0.4 * sin(FrameTimer * 0.006);
    float star = (exp(-abs(g.x) * 0.9) * exp(-abs(g.y) * 0.12) + exp(-abs(g.y) * 0.9) * exp(-abs(g.x) * 0.12)) * tw;
    col = lerp(col, float3(1.0, 1.0, 1.0), saturate(glint * 0.9));
    float aura = exp(-max(k - 1.0, 0.0) * 5.5) * (1.0 - inside);
    c += base * aura * 0.42;
    c = lerp(c, float3(0.02, 0.02, 0.02), rim * 0.85);
    c = lerp(c, col, inside);
    c += float3(1.0, 1.0, 1.0) * saturate(star * 0.55) * (1.0 - inside * 0.5);
    return c;
}

float4 PT_PS(float4 position : SV_Position, float2 uv : TEXCOORD) : SV_Target
{
    float4 c = tex2D(PT_BackBuffer, uv);
    if (ParryState.z < 0.5)
        return c;
    float2 p = (uv - ParryState.xy) * float2(BUFFER_WIDTH, BUFFER_HEIGHT) * (1080.0 / BUFFER_HEIGHT);
    c.rgb = PT_Gem(c.rgb, p, ParryState.z > 1.5);
    return c;
}

technique ParryTrainer < ui_label = "Parry Visualizer"; >
{
    pass { VertexShader = PT_VS; PixelShader = PT_PS; }
}
