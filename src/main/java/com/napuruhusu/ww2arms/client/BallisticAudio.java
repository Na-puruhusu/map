package com.napuruhusu.ww2arms.client;

import com.napuruhusu.ww2arms.ClientConfig;
import com.napuruhusu.ww2arms.audio.GunSounds;
import com.napuruhusu.ww2arms.item.GunDefs;
import com.napuruhusu.ww2arms.network.GunShotPacket;
import com.napuruhusu.ww2arms.registry.ModSounds;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/**
 * What a listener hears and sees of a shot: the supersonic crack along the bullet path,
 * the muzzle report arriving at the speed of sound (with a darker, longer recording for
 * distant shots), near-miss whizzes with suppression, and the impact. Own shots are played
 * immediately by {@link #playOwnShot}.
 */
public final class BallisticAudio {
    private BallisticAudio() {
    }

    private static final class Task {
        final long dueTick;
        final Runnable action;

        Task(long dueTick, Runnable action) {
            this.dueTick = dueTick;
            this.action = action;
        }
    }

    private static final List<Task> QUEUE = new ArrayList<>();
    private static long lastTinnitusTick = -1000L;

    // -------------------------------------------------------------------- local shot

    /** Our own shot: no travel delay, plus the echo tail of the room we are standing in. */
    public static void playOwnShot(Minecraft mc, Player player, String gunId) {
        Level level = mc.level;
        if (level == null) {
            return;
        }
        float pitch = 0.97F + player.getRandom().nextFloat() * 0.06F;
        level.playLocalSound(player.getX(), player.getEyeY(), player.getZ(),
                ModSounds.get(GunSounds.reportName(gunId, 0D)), SoundSource.PLAYERS, 4.0F, pitch, false);
        if (ClientConfig.ROOM_REVERB.get()) {
            String tail = AcousticEnvironment.INSTANCE.tailName();
            if (tail != null) {
                level.playLocalSound(player.getX(), player.getEyeY(), player.getZ(), ModSounds.get(tail),
                        SoundSource.PLAYERS, 2.5F * AcousticEnvironment.INSTANCE.tailVolume(), pitch, false);
            }
        }
    }

    // ----------------------------------------------------------------- remote shots

    public static void onShot(GunShotPacket p) {
        Minecraft mc = Minecraft.getInstance();
        Player me = mc.player;
        Level level = mc.level;
        if (me == null || level == null) {
            return;
        }
        Vec3 muzzle = new Vec3(p.x(), p.y(), p.z());
        Vec3 dir = new Vec3(p.dx(), p.dy(), p.dz());
        double length = p.length();
        boolean own = p.shooterId() == me.getId();

        if (!own && ClientConfig.BALLISTIC_AUDIO.get()) {
            String gunId = GunDefs.GUNS.get(Mth.clamp(p.gunIndex(), 0, GunDefs.GUNS.size() - 1)).id();
            Vec3 ear = me.getEyePosition();
            double dist = ear.distanceTo(muzzle);
            report(level, gunId, muzzle, dist);
            crackAndWhiz(level, me, ear, muzzle, dir, length);
        }
        if (ClientConfig.IMPACT_EFFECTS.get() && p.hitType() == 1) {
            impact(level, me, muzzle.add(dir.scale(length)), dir);
        }
    }

    /** The muzzle report: arrives after dist / speed-of-sound seconds. */
    private static void report(Level level, String gunId, Vec3 muzzle, double dist) {
        SoundEvent sound = ModSounds.get(GunSounds.reportName(gunId, dist));
        // OpenAL attenuates linearly to zero at 16 * volume blocks; aim for half gain at the listener.
        float volume = (float) Mth.clamp(dist / 8.0D, 4.0D, 64.0D);
        float pitch = 0.97F + level.random.nextFloat() * 0.06F;
        long delay = Math.round(dist / GunSounds.SOUND_SPEED * 20.0D);
        schedule(level, delay, () -> level.playLocalSound(muzzle.x, muzzle.y, muzzle.z, sound,
                SoundSource.PLAYERS, volume, pitch, false));
        // Distant shots come with a room echo too when we are enclosed (muffled by walls).
        if (ClientConfig.ROOM_REVERB.get() && dist > GunSounds.CLOSE_RANGE) {
            String tail = AcousticEnvironment.INSTANCE.tailName();
            if (tail != null) {
                float tv = 1.5F * AcousticEnvironment.INSTANCE.tailVolume();
                schedule(level, delay + 1, () -> level.playLocalSound(muzzle.x, muzzle.y, muzzle.z,
                        ModSounds.get(tail), SoundSource.PLAYERS, tv * 8F, pitch, false));
            }
        }
    }

    /**
     * The supersonic bullet is heard where its path comes closest to the listener, before the
     * report. Within a few blocks it is a whizz and the player flinches (suppression).
     */
    private static void crackAndWhiz(Level level, Player me, Vec3 ear, Vec3 muzzle, Vec3 dir, double length) {
        double t = Mth.clamp(ear.subtract(muzzle).dot(dir), 0.0D, length);
        Vec3 closest = muzzle.add(dir.scale(t));
        double lateral = ear.distanceTo(closest);
        boolean passes = t > 2.0D && t < length - 0.5D;
        if (lateral > 45.0D || (t < 2.0D) || length < 3.0D) {
            return; // behind the shooter or too far from the path: only the report arrives
        }
        long delay = Math.round(t / GunSounds.BULLET_SPEED * 20.0D);
        boolean whiz = passes && lateral < 6.0D;
        SoundEvent sound = ModSounds.get(whiz ? "bullet_whiz" : "bullet_crack");
        float volume = (float) Mth.clamp(4.0D - lateral / 12.0D, 1.0D, 4.0D);
        float pitch = 0.92F + level.random.nextFloat() * 0.16F;
        schedule(level, delay, () -> level.playLocalSound(closest.x, closest.y, closest.z, sound,
                SoundSource.PLAYERS, volume, pitch, false));

        if (whiz && lateral < 3.5D) {
            float closeness = (float) (1.0D - lateral / 3.5D);
            schedule(level, delay, () -> CameraEffects.INSTANCE.onNearMiss(closeness));
            long now = level.getGameTime();
            if (lateral < 1.3D && now - lastTinnitusTick > 160L) {
                lastTinnitusTick = now;
                schedule(level, delay, () -> level.playLocalSound(me.getX(), me.getEyeY(), me.getZ(),
                        ModSounds.get("tinnitus"), SoundSource.PLAYERS, 0.35F, 1.0F, false));
            }
        }
    }

    /** Dust where the bullet struck a block, and sometimes a ricochet. */
    private static void impact(Level level, Player me, Vec3 point, Vec3 dir) {
        if (me.getEyePosition().distanceToSqr(point) > 90.0D * 90.0D) {
            return;
        }
        Vec3 inside = point.add(dir.scale(0.05D));
        BlockState state = level.getBlockState(BlockPos.containing(inside.x, inside.y, inside.z));
        if (state.isAir()) {
            return;
        }
        for (int i = 0; i < 7; i++) {
            level.addParticle(new BlockParticleOption(ParticleTypes.BLOCK, state), point.x, point.y, point.z,
                    (level.random.nextDouble() - 0.5D) * 0.25D - dir.x * 0.05D,
                    level.random.nextDouble() * 0.2D,
                    (level.random.nextDouble() - 0.5D) * 0.25D - dir.z * 0.05D);
        }
        level.addParticle(ParticleTypes.SMOKE, point.x, point.y, point.z, 0.0D, 0.02D, 0.0D);
        float dist = (float) me.getEyePosition().distanceTo(point);
        long delay = Math.round(dist / GunSounds.SOUND_SPEED * 20.0D);
        schedule(level, delay, () -> {
            level.playLocalSound(point.x, point.y, point.z, state.getSoundType().getHitSound(),
                    SoundSource.BLOCKS, 1.2F, 1.4F, false);
            if (level.random.nextFloat() < 0.3F) {
                level.playLocalSound(point.x, point.y, point.z, ModSounds.get("impact_ricochet"),
                        SoundSource.PLAYERS, 1.6F, 0.9F + level.random.nextFloat() * 0.3F, false);
            }
        });
    }

    // ---------------------------------------------------------------- scheduling

    private static void schedule(Level level, long delayTicks, Runnable action) {
        if (delayTicks <= 0L) {
            action.run();
        } else {
            QUEUE.add(new Task(level.getGameTime() + delayTicks, action));
        }
    }

    /** Runs due tasks. Call every client tick. */
    public static void clientTick(Minecraft mc) {
        if (mc.level == null) {
            QUEUE.clear();
            return;
        }
        long now = mc.level.getGameTime();
        Iterator<Task> it = QUEUE.iterator();
        List<Runnable> due = new ArrayList<>();
        while (it.hasNext()) {
            Task t = it.next();
            if (t.dueTick <= now) {
                due.add(t.action);
                it.remove();
            }
        }
        for (Runnable r : due) {
            r.run();
        }
    }
}
