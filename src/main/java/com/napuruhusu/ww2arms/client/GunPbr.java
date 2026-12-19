package com.napuruhusu.ww2arms.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.napuruhusu.ww2arms.ClientConfig;
import com.napuruhusu.ww2arms.Ww2Arms;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.RegisterShadersEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import java.util.HashMap;
import java.util.Map;

/**
 * Physically based shading for the first-person gun: normal map, metalness/roughness,
 * sun highlights and a sky reflection (assets/ww2arms/shaders/core/gun_pbr.*).
 *
 * Safety: if the shader fails to load or compile, or a shader-pack mod is installed, or the
 * option is off, {@link #active()} is false and the normal vanilla-lit rendering is used.
 */
@Mod.EventBusSubscriber(modid = Ww2Arms.MODID, bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class GunPbr {
    private static final org.slf4j.Logger LOGGER = com.mojang.logging.LogUtils.getLogger();
    private static ShaderInstance shader;
    private static final Map<ResourceLocation, RenderType> TYPES = new HashMap<>();

    private GunPbr() {
    }

    @SubscribeEvent
    public static void onRegisterShaders(RegisterShadersEvent event) {
        try {
            event.registerShader(new ShaderInstance(event.getResourceProvider(),
                    new ResourceLocation(Ww2Arms.MODID, "gun_pbr"), DefaultVertexFormat.NEW_ENTITY),
                    loaded -> shader = loaded);
        } catch (Exception e) {
            shader = null;
            LOGGER.error("Gun PBR shader failed to load, using the plain renderer", e);
        }
    }

    /** True when the PBR path can be used right now. */
    public static boolean active() {
        if (shader == null || !ClientConfig.PBR_SHADER.get()) {
            return false;
        }
        return !(ModList.get().isLoaded("oculus") || ModList.get().isLoaded("iris"));
    }

    /** Render type that draws with the PBR shader and the albedo + _n + _s textures of a gun. */
    public static RenderType type(ResourceLocation albedo) {
        return TYPES.computeIfAbsent(albedo, GunPbr::create);
    }

    private static ResourceLocation suffixed(ResourceLocation loc, String suffix) {
        String path = loc.getPath();
        int dot = path.lastIndexOf('.');
        return new ResourceLocation(loc.getNamespace(), path.substring(0, dot) + suffix + path.substring(dot));
    }

    private static RenderType create(ResourceLocation albedo) {
        ResourceLocation normal = suffixed(albedo, "_n");
        ResourceLocation spec = suffixed(albedo, "_s");
        return new RenderType("ww2arms_gun_pbr", DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS,
                262144, true, false,
                () -> {
                    Minecraft mc = Minecraft.getInstance();
                    RenderSystem.enableDepthTest();
                    RenderSystem.depthFunc(515);
                    RenderSystem.disableCull();
                    mc.gameRenderer.lightTexture().turnOnLightLayer();
                    mc.gameRenderer.overlayTexture().setupOverlayColor();
                    RenderSystem.setShader(() -> shader);
                    RenderSystem.setShaderTexture(0, albedo);
                    RenderSystem.setShaderTexture(3, normal);
                    RenderSystem.setShaderTexture(4, spec);
                    updateUniforms(mc);
                },
                () -> {
                    Minecraft mc = Minecraft.getInstance();
                    mc.gameRenderer.lightTexture().turnOffLightLayer();
                    mc.gameRenderer.overlayTexture().teardownOverlayColor();
                    RenderSystem.enableCull();
                }) {
        };
    }

    private static void set(String name, Vector3f v) {
        shader.safeGetUniform(name).set(v.x, v.y, v.z);
    }

    /** Sun / sky parameters in eye space (the hand is drawn in eye space). */
    private static void updateUniforms(Minecraft mc) {
        ClientLevel level = mc.level;
        if (shader == null || level == null) {
            return;
        }
        float pt = mc.getFrameTime();
        Camera camera = mc.gameRenderer.getMainCamera();
        Quaternionf toEye = new Quaternionf(camera.rotation()).conjugate();

        float angle = level.getSunAngle(pt);
        Vector3f sun = new Vector3f(-Mth.sin(angle), Mth.cos(angle), 0F);
        float day = Mth.clamp(sun.y * 3F + 0.2F, 0F, 1F);
        float rain = level.getRainLevel(pt);
        Vector3f dir;
        Vector3f col;
        if (sun.y > -0.08F) {
            dir = new Vector3f(sun);
            float warm = Mth.clamp(sun.y * 2.5F, 0F, 1F);
            col = new Vector3f(Mth.lerp(warm, 1.0F, 0.85F), Mth.lerp(warm, 0.55F, 0.82F),
                    Mth.lerp(warm, 0.30F, 0.74F)).mul(0.95F * day);
        } else {
            dir = new Vector3f(sun).negate();
            col = new Vector3f(0.05F, 0.07F, 0.12F);
        }
        col.mul(1F - 0.85F * rain);
        toEye.transform(dir);
        Vector3f up = toEye.transform(new Vector3f(0F, 1F, 0F));

        Vec3 skyColor = level.getSkyColor(camera.getPosition(), pt);
        Vector3f zenith = new Vector3f((float) skyColor.x, (float) skyColor.y, (float) skyColor.z);
        Vector3f horizon = new Vector3f(zenith).lerp(new Vector3f(day, day, day), 0.5F);

        set("SunDir", dir);
        set("SunColor", col);
        set("UpView", up);
        set("SkyZenith", zenith);
        set("SkyHorizon", horizon);
    }
}
