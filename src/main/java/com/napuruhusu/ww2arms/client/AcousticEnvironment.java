package com.napuruhusu.ww2arms.client;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * Cheap estimate of how enclosed the listener is, from a ring of rays around the head.
 * Used to add a room-size dependent echo tail to gunshots (open field: none, corridor or
 * cave: short and tight, large hall: long and dark).
 */
public final class AcousticEnvironment {
    public static final AcousticEnvironment INSTANCE = new AcousticEnvironment();

    private static final double MAX_DIST = 24.0D;
    private static final int HORIZONTAL_RAYS = 12;

    private float enclosure;
    private float meanDistance = (float) MAX_DIST;

    /** 0 = open air, 1 = tightly enclosed. */
    public float getEnclosure() {
        return enclosure;
    }

    /** Average distance to the surrounding walls in blocks (capped at 24). */
    public float getMeanDistance() {
        return meanDistance;
    }

    /** Call every client tick; recomputes every few ticks. */
    public void clientTick(Minecraft mc) {
        Player p = mc.player;
        Level level = mc.level;
        if (p == null || level == null) {
            enclosure = 0F;
            return;
        }
        if (p.tickCount % 8 != 0) {
            return;
        }
        Vec3 eye = p.getEyePosition();
        int rays = 0;
        int hits = 0;
        double distSum = 0D;
        double hitDistSum = 0D;
        // horizontal ring, a ring pointing 40 degrees up, and straight up
        for (int ring = 0; ring < 2; ring++) {
            double pitch = ring == 0 ? 0.0D : Math.toRadians(40.0D);
            for (int i = 0; i < HORIZONTAL_RAYS; i++) {
                double yaw = Math.PI * 2.0D * i / HORIZONTAL_RAYS;
                Vec3 dir = new Vec3(Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch), Math.sin(yaw) * Math.cos(pitch));
                double d = cast(level, p, eye, dir);
                rays++;
                distSum += d;
                if (d < MAX_DIST) {
                    hits++;
                    hitDistSum += d;
                }
            }
        }
        double up = cast(level, p, eye, new Vec3(0, 1, 0));
        rays += 3; // a roof counts triple: it is what makes a space "indoor"
        distSum += up * 3;
        if (up < MAX_DIST) {
            hits += 3;
            hitDistSum += up * 3;
        }
        float hitFraction = hits / (float) rays;
        float meanHit = hits > 0 ? (float) (hitDistSum / hits) : (float) MAX_DIST;
        enclosure = hitFraction * (0.45F + 0.55F * (1F - meanHit / (float) MAX_DIST));
        meanDistance = (float) (distSum / rays);
    }

    private static double cast(Level level, Player p, Vec3 eye, Vec3 dir) {
        Vec3 end = eye.add(dir.scale(MAX_DIST));
        BlockHitResult hit = level.clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER,
                ClipContext.Fluid.NONE, p));
        return hit.getType() == HitResult.Type.MISS ? MAX_DIST : eye.distanceTo(hit.getLocation());
    }

    /** Name of the echo tail to layer onto a shot heard here, or null for open air. */
    public String tailName() {
        if (enclosure < 0.3F) {
            return null;
        }
        return meanDistance < 8F ? "tail_small" : "tail_large";
    }

    /** Volume of that tail, 0..1. */
    public float tailVolume() {
        return Math.min(1F, (enclosure - 0.25F) * 1.6F);
    }
}
