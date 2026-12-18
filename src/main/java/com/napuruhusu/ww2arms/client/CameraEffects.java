package com.napuruhusu.ww2arms.client;

import com.napuruhusu.ww2arms.ClientConfig;
import com.napuruhusu.ww2arms.item.GunItem;
import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * Camera movement layered on top of the normal camera: spring based kicks (shots, landing,
 * near misses), strafe lean and aiming sway. Everything here is visual only; the direction
 * of shots always comes from the real look direction.
 *
 * Angles are in degrees. Pitch is positive when looking down (Minecraft convention).
 */
public final class CameraEffects {
    public static final CameraEffects INSTANCE = new CameraEffects();

    // spring: x'' = -K x - C x'
    private static final float K = 190F;
    private static final float C = 9.5F;
    /** Initial velocity per degree of requested peak amplitude. */
    private static final float IMPULSE = 19F;

    private final float[] pos = new float[3]; // pitch, yaw, roll
    private final float[] vel = new float[3];

    private float lean;
    private float fovPulse;
    private float suppression;
    private long lastNanos = -1L;

    private boolean wasOnGround = true;
    private double lastAirVy;

    // ------------------------------------------------------------------ triggers

    /** A shot fired by the local player. {@code strength} is gun specific, around 1. */
    public void onShot(float strength, boolean ads) {
        float s = ClientConfig.motionScale() * ClientConfig.SHOT_KICK.get().floatValue() * strength
                * (ads ? 0.55F : 1F);
        if (s <= 0F) {
            return;
        }
        RandomHolder r = RandomHolder.INSTANCE;
        kick(-1.1F * s, r.signed() * 0.45F * s, r.signed() * 0.7F * s);
        fovPulse = Math.max(fovPulse, 1.6F * s);
    }

    /** A bullet passed close to the player. {@code closeness} 0..1 (1 = very close). */
    public void onNearMiss(float closeness) {
        float s = ClientConfig.motionScale();
        suppression = Math.min(1F, suppression + 0.55F * closeness);
        if (s > 0F) {
            RandomHolder r = RandomHolder.INSTANCE;
            kick(r.signed() * 0.8F * closeness * s, r.signed() * 1.0F * closeness * s,
                    r.signed() * 1.6F * closeness * s);
        }
    }

    private void kick(float pitch, float yaw, float roll) {
        vel[0] += pitch * IMPULSE;
        vel[1] += yaw * IMPULSE;
        vel[2] += roll * IMPULSE;
    }

    public float getSuppression() {
        return suppression;
    }

    public float getFovPulse() {
        return fovPulse;
    }

    // ------------------------------------------------------------------ per tick

    public void clientTick(Minecraft mc) {
        Player p = mc.player;
        if (p == null || mc.level == null) {
            reset();
            return;
        }
        boolean onGround = p.onGround();
        Vec3 delta = p.getDeltaMovement();
        if (!onGround) {
            lastAirVy = delta.y;
        } else if (!wasOnGround && lastAirVy < -0.5D && !p.isInWater() && !p.getAbilities().flying) {
            float dip = (float) Mth.clamp((-lastAirVy - 0.45D) * 4.2D, 0.4D, 6.5D);
            float s = ClientConfig.motionScale() * ClientConfig.LANDING_DIP.get().floatValue();
            kick(dip * s, 0F, 0F);
        }
        wasOnGround = onGround;
    }

    private void reset() {
        java.util.Arrays.fill(pos, 0F);
        java.util.Arrays.fill(vel, 0F);
        lean = 0F;
        fovPulse = 0F;
        suppression = 0F;
        lastNanos = -1L;
        wasOnGround = true;
    }

    // ------------------------------------------------------------------ per frame

    /** Advances the springs; returns the camera angle offsets {pitch, yaw, roll}. */
    public float[] frame(Minecraft mc, float partial) {
        long now = System.nanoTime();
        float dt = lastNanos < 0 ? 0F : Mth.clamp((now - lastNanos) / 1.0E9F, 0F, 0.05F);
        lastNanos = now;

        Player p = mc.player;
        float scale = ClientConfig.motionScale();
        float[] out = new float[3];
        if (p == null) {
            return out;
        }

        // springs (two substeps keep it stable at low frame rates)
        for (int step = 0; step < 2; step++) {
            float h = dt / 2F;
            for (int i = 0; i < 3; i++) {
                vel[i] += (-K * pos[i] - C * vel[i]) * h;
                pos[i] += vel[i] * h;
            }
        }
        fovPulse *= (float) Math.exp(-dt * 9F);
        suppression = Math.max(0F, suppression - dt * 0.45F);

        // strafe lean: roll opposite to sideways velocity relative to the view direction
        Vec3 v = p.getDeltaMovement();
        float yawRad = (float) Math.toRadians(p.getYRot());
        double right = v.x * -Math.cos(yawRad) + v.z * -Math.sin(yawRad);
        float leanTarget = (float) Mth.clamp(right / 0.22D, -1D, 1D)
                * ClientConfig.STRAFE_LEAN.get().floatValue() * scale;
        lean += (leanTarget - lean) * (1F - (float) Math.exp(-dt * 7F));

        float pitch = pos[0];
        float yaw = pos[1];
        float roll = pos[2] + lean;

        // aiming sway with a rifle in hand
        if (p.getMainHandItem().getItem() instanceof GunItem) {
            float ads = ClientGunState.INSTANCE.getAdsProgress();
            if (ads > 0.01F) {
                float t = (System.nanoTime() / 1.0E9F);
                float steady = p.isCrouching() ? 0.5F : 1F;
                float a = ads * steady * scale * ClientConfig.BREATHING_SWAY.get().floatValue();
                pitch += (Mth.sin(t * 1.15F) * 0.10F + Mth.sin(t * 2.9F + 1F) * 0.03F) * a;
                yaw += (Mth.sin(t * 0.73F + 2F) * 0.09F + Mth.sin(t * 2.3F) * 0.025F) * a;
            }
        }
        out[0] = pitch * (scale > 0F ? 1F : 0F);
        out[1] = yaw * (scale > 0F ? 1F : 0F);
        out[2] = roll * (scale > 0F ? 1F : 0F);
        return out;
    }

    /** Tiny helper so the random source is easy to find and replace. */
    private static final class RandomHolder {
        static final RandomHolder INSTANCE = new RandomHolder();
        private final java.util.Random random = new java.util.Random();

        float signed() {
            return random.nextFloat() * 2F - 1F;
        }
    }
}
