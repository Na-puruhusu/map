package com.napuruhusu.ww2arms.client;

import com.napuruhusu.ww2arms.ClientConfig;
import com.napuruhusu.ww2arms.item.GunDef;
import com.napuruhusu.ww2arms.item.GunItem;
import com.napuruhusu.ww2arms.network.GunInputPacket;
import com.napuruhusu.ww2arms.network.ModNetwork;
import com.napuruhusu.ww2arms.registry.ModSounds;
import net.minecraft.client.Minecraft;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Client side state machine of the gun in the local player's main hand: which animation is
 * playing, how far the player has zoomed in, view sway. Animations are predicted locally
 * (so they start on the same frame as the click) while the server stays authoritative for
 * ammo, hits and reload completion (the ammo count is read from the synced stack NBT).
 */
public final class ClientGunState {
    public static final ClientGunState INSTANCE = new ClientGunState();

    /** Camera kick per shot in degrees (pitch). */
    private static final float RECOIL_HIP = 2.6F;
    private static final float RECOIL_ADS = 1.5F;
    /** Seconds the draw (take out) animation lasts, including the view blend. */
    private static final float DRAW_SECONDS = 0.7F;
    /** Time constant of the ADS/sprint blends, per second. */
    private static final float BLEND_RATE = 13F;

    private float fireStart = -100F;
    private float reloadStart = -100F;
    private float drawStart = -100F;
    private float dryStart = -100F;
    private float lastFireT = -1F;
    private float lastReloadT = -1F;
    private float lastDrawT = -1F;
    private float lastDryT = -1F;
    private float inspectStart = -100F;
    private float lastInspectT = -1F;

    // movement bob state
    private float moveAmt;
    private float airY;

    private float adsT;
    private float sprintT;
    private float lastNow = -1F;
    private boolean adsHeld;

    private Item lastItem;
    private int lastSlot = -1;

    private float swayPitch;
    private float swayYaw;
    private float lastYaw;
    private float lastPitch;
    private boolean haveLastRot;

    private GunPose pose;
    private GunModelData poseModel;

    public float getAdsProgress() {
        return adsT * (1F - sprintT);
    }

    private static float now(Minecraft mc, float partial) {
        return (mc.level.getGameTime() + partial) / 20F;
    }

    /** Local reload prediction for HUD purposes (needs only the gun definition). */
    public boolean isReloadingNow(Minecraft mc, GunDef def) {
        return mc.level != null && now(mc, mc.getFrameTime()) - reloadStart < def.reloadTicks() / 20F;
    }

    // ------------------------------------------------------------------ input

    /** Runs every client tick (20 Hz). */
    public void clientTick(Minecraft mc) {
        Player player = mc.player;
        if (player == null || mc.level == null) {
            return;
        }
        ItemStack held = player.getMainHandItem();
        if (!(held.getItem() instanceof GunItem gun)) {
            resetAll();
            return;
        }
        float now = now(mc, 0F);
        int slot = player.getInventory().selected;
        if (held.getItem() != lastItem || slot != lastSlot) {
            fireStart = reloadStart = dryStart = inspectStart = -100F;
            drawStart = now;
            lastDrawT = -1F;
        }
        lastItem = held.getItem();
        lastSlot = slot;

        GunDef def = gun.getDef();
        boolean reloading = now - reloadStart < def.reloadTicks() / 20F;
        // The server cancels a reload it did not accept (or after a slot switch).
        if (reloading && now - reloadStart > 0.3F
                && !GunItem.isReloading(held, mc.level.getGameTime())) {
            reloadStart = -100F;
            reloading = false;
        }

        boolean inGame = mc.screen == null && mc.isWindowActive();
        adsHeld = inGame && mc.options.keyUse.isDown() && !reloading && !player.isSprinting();
        if (adsHeld || player.isSprinting() || reloading) {
            inspectStart = -100F;   // aiming, sprinting or reloading ends the inspection
        }
        while (GunKeys.INSPECT.consumeClick()) {
            if (inGame) {
                tryInspect(mc, player, held, gun);
            }
        }
        while (GunKeys.RELOAD.consumeClick()) {
            if (inGame) {
                tryReload(mc, player, held, gun);
            }
        }
    }

    private boolean fireLast;

    private void resetAll() {
        adsHeld = false;
        adsT = 0F;
        sprintT = 0F;
        lastItem = null;
        lastSlot = -1;
        lastNow = -1F;
        haveLastRot = false;
        fireStart = reloadStart = drawStart = dryStart = inspectStart = -100F;
    }

    private boolean busy(float now, GunDef def, ItemStack stack, Minecraft mc) {
        return now - fireStart < def.cycleTicks() / 20F
                || now - reloadStart < def.reloadTicks() / 20F
                || now - drawStart < DRAW_SECONDS * 0.5F
                || GunItem.isReloading(stack, mc.level.getGameTime());
    }

    /** G key: look the weapon over (TaCZ-style inspect animation). */
    private void tryInspect(Minecraft mc, Player player, ItemStack stack, GunItem gun) {
        GunAssets.Entry entry = GunAssets.INSTANCE.get(gun.getDef().id(), mc.getResourceManager());
        if (entry == null || !entry.anim.has("inspect") || player.isSprinting() || adsHeld) {
            return;
        }
        float now = now(mc, mc.getFrameTime());
        if (busy(now, gun.getDef(), stack, mc) || now - inspectStart < entry.anim.clip("inspect").length) {
            return;
        }
        inspectStart = now;
        lastInspectT = -1F;
    }

    /** Left click. */
    public void tryFire(Minecraft mc, Player player, ItemStack stack, GunItem gun) {
        if (mc.level == null || mc.screen != null) {
            return;
        }
        float now = now(mc, mc.getFrameTime());
        GunDef def = gun.getDef();
        if (busy(now, def, stack, mc)) {
            return;
        }
        if (GunItem.getAmmo(stack) <= 0) {
            if (!tryReload(mc, player, stack, gun) && now - dryStart > 0.4F) {
                dryStart = now;
                lastDryT = -1F;
            }
            return;
        }
        inspectStart = -100F;
        fireStart = now;
        lastFireT = -1F;
        fireLast = GunItem.getAmmo(stack) == 1;
        boolean ads = getAdsProgress() > 0.6F;
        ModNetwork.CHANNEL.sendToServer(new GunInputPacket(GunInputPacket.Action.FIRE, ads));
        float kick = ads ? RECOIL_ADS : RECOIL_HIP;
        CameraEffects.INSTANCE.onShot(kick / RECOIL_HIP * 1.15F, ads);
        BallisticAudio.playOwnShot(mc, player, gun.getDef().id());
        player.setXRot(player.getXRot() - kick);
        player.setYRot(player.getYRot() + (player.getRandom().nextFloat() - 0.5F) * 0.8F);
    }

    /** @return true if a reload was started */
    public boolean tryReload(Minecraft mc, Player player, ItemStack stack, GunItem gun) {
        if (mc.level == null) {
            return false;
        }
        float now = now(mc, mc.getFrameTime());
        GunDef def = gun.getDef();
        if (busy(now, def, stack, mc) || GunItem.getAmmo(stack) >= def.magazine()) {
            return false;
        }
        if (!player.getAbilities().instabuild && !hasAmmo(player, gun)) {
            return false;
        }
        inspectStart = -100F;
        reloadStart = now;
        lastReloadT = -1F;
        ModNetwork.CHANNEL.sendToServer(new GunInputPacket(GunInputPacket.Action.RELOAD, false));
        return true;
    }

    private static boolean hasAmmo(Player player, GunItem gun) {
        Inventory inv = player.getInventory();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            if (inv.getItem(i).is(gun.getAmmoItem())) {
                return true;
            }
        }
        return false;
    }

    // ----------------------------------------------------------------- render

    private static float smooth(float f) {
        f = Mth.clamp(f, 0F, 1F);
        return f * f * (3F - 2F * f);
    }

    private static void blend(GunModelData.View out, GunModelData.View a, GunModelData.View b, float f) {
        for (int i = 0; i < 3; i++) {
            out.pos[i] = Mth.lerp(f, a.pos[i], b.pos[i]);
            out.rot[i] = Mth.lerp(f, a.rot[i], b.rot[i]);
        }
        out.scale = Mth.lerp(f, a.scale, b.scale);
    }

    private void playCues(Minecraft mc, Player player, GunAnimationData.Clip clip, float t, float last) {
        for (GunAnimationData.Cue cue : clip.cues) {
            if (cue.t > last && cue.t <= t) {
                mc.level.playLocalSound(player.getX(), player.getEyeY(), player.getZ(),
                        ModSounds.get(cue.sound), SoundSource.PLAYERS, 0.9F, 1.0F, false);
            }
        }
    }

    /**
     * Builds the pose for the current frame and draws the gun in first person.
     * The PoseStack is the one given by RenderHandEvent (camera space, 1 unit = 1 block).
     */
    public void renderFirstPerson(Minecraft mc, Player player, GunItem gun, GunAssets.Entry entry,
                                  com.mojang.blaze3d.vertex.PoseStack ps,
                                  net.minecraft.client.renderer.MultiBufferSource buffers,
                                  int light, float partial) {
        GunModelData model = entry.model;
        GunAnimationData anim = entry.anim;
        float now = now(mc, partial);
        float dt = lastNow < 0F ? 0F : Mth.clamp(now - lastNow, 0F, 0.1F);
        lastNow = now;

        boolean reloading = now - reloadStart < anim.clip("reload").length;
        float follow = 1F - (float) Math.exp(-dt * BLEND_RATE);
        adsT += ((adsHeld ? 1F : 0F) - adsT) * follow;
        float sprintTarget = player.isSprinting() && !reloading && now - fireStart > anim.clip("fire").length * 0.5F
                ? 1F : 0F;
        sprintT += (sprintTarget - sprintT) * follow;

        // ---- pose: idle loop, then whichever one-shot clips are running
        if (pose == null || poseModel != model) {
            pose = new GunPose(model);
            poseModel = model;
        }
        pose.reset();
        anim.clip("idle").apply(pose, now);

        GunAnimationData.Clip fire = fireLast && anim.has("fire_last") ? anim.clip("fire_last") : anim.clip("fire");
        GunAnimationData.Clip reload = anim.clip("reload");
        GunAnimationData.Clip draw = anim.clip("draw");
        GunAnimationData.Clip dry = anim.clip("dry");
        float tFire = now - fireStart;
        float tReload = now - reloadStart;
        float tDraw = now - drawStart;
        float tDry = now - dryStart;
        if (anim.has("empty") && GunItem.getAmmo(player.getMainHandItem()) <= 0 && tReload > reload.length + 0.1F) {
            anim.clip("empty").apply(pose, 0F);   // bolt locked open on an empty rifle
        }
        if (tDraw >= 0F && tDraw < draw.length) {
            draw.apply(pose, tDraw);
            playCues(mc, player, draw, tDraw, lastDrawT);
            lastDrawT = tDraw;
        }
        float tInspect = now - inspectStart;
        if (anim.has("inspect") && tInspect >= 0F && tInspect < anim.clip("inspect").length) {
            GunAnimationData.Clip insp = anim.clip("inspect");
            insp.apply(pose, tInspect);
            playCues(mc, player, insp, tInspect, lastInspectT);
            lastInspectT = tInspect;
        }
        if (tDry >= 0F && tDry < dry.length) {
            dry.apply(pose, tDry);
            playCues(mc, player, dry, tDry, lastDryT);
            lastDryT = tDry;
        }
        if (tFire >= 0F && tFire < fire.length) {
            fire.apply(pose, tFire);
            playCues(mc, player, fire, tFire, lastFireT);
            lastFireT = tFire;
        }
        if (tReload >= 0F && tReload < reload.length) {
            reload.apply(pose, tReload);
            playCues(mc, player, reload, tReload, lastReloadT);
            lastReloadT = tReload;
        }

        // ---- view: hip <-> ADS <-> sprint, plus the take-out motion
        GunModelData.View hip = model.view("hip");
        GunModelData.View ads = model.view("ads");
        GunModelData.View sprint = model.view("sprint");
        GunModelData.View drawView = model.view("draw");
        GunModelData.View v = new GunModelData.View();
        GunModelData.View tmp = new GunModelData.View();
        blend(tmp, hip, ads, adsT);
        blend(v, tmp, sprint, sprintT);
        if (tDraw < DRAW_SECONDS) {
            blend(tmp, drawView, v, smooth(tDraw / DRAW_SECONDS));
            v = tmp;
        }

        // ---- walking / sprinting bob and air sway (damped by aiming)
        float bobX = 0F;
        float bobY = 0F;
        float bobRoll = 0F;
        float bobPitch = 0F;
        float motion = ClientConfig.motionScale();
        if (motion > 0F) {
            net.minecraft.world.phys.Vec3 vel = player.getDeltaMovement();
            float hSpeed = (float) Math.sqrt(vel.x * vel.x + vel.z * vel.z);
            float moveTarget = player.onGround() && !player.getAbilities().flying
                    ? Mth.clamp(hSpeed / 0.2F, 0F, 1.6F) : 0F;
            moveAmt += (moveTarget - moveAmt) * follow;
            float airTarget = player.onGround() ? 0F : Mth.clamp((float) -vel.y * 70F, -26F, 26F);
            airY += (airTarget - airY) * follow;
            float phase = Mth.lerp(partial, player.walkDistO, player.walkDist) * 3.4F;
            float quiet = 1F - 0.92F * getAdsProgress();
            float amp = moveAmt * quiet * (1F + 0.8F * sprintT) * motion;
            bobX = (float) Math.sin(phase) * 3.4F * amp;
            bobY = (float) Math.sin(phase * 2F) * 2.8F * amp + airY * (1F - 0.7F * getAdsProgress()) * motion;
            bobRoll = (float) Math.sin(phase) * 0.9F * amp;
            bobPitch = (float) Math.cos(phase * 2F) * 0.5F * amp;
        }

        // ---- view sway from mouse movement (damped spring)
        float yaw = Mth.rotLerp(partial, player.yRotO, player.getYRot());
        float pitch = Mth.lerp(partial, player.xRotO, player.getXRot());
        if (haveLastRot) {
            float dYaw = Mth.wrapDegrees(yaw - lastYaw);
            float dPitch = pitch - lastPitch;
            float keep = (float) Math.exp(-dt * 9F);
            float gain = 0.35F * (1F - 0.7F * getAdsProgress());
            swayYaw = Mth.clamp(swayYaw * keep + dYaw * gain, -5F, 5F);
            swayPitch = Mth.clamp(swayPitch * keep + dPitch * gain, -5F, 5F);
        }
        lastYaw = yaw;
        lastPitch = pitch;
        haveLastRot = true;

        ps.pushPose();
        ps.translate((v.pos[0] + bobX) * 0.001F, (v.pos[1] + bobY) * 0.001F, v.pos[2] * 0.001F);
        ps.mulPose(new org.joml.Quaternionf().rotationZYX(
                (float) Math.toRadians(v.rot[2] + bobRoll),
                (float) Math.toRadians(v.rot[1] + swayYaw),
                (float) Math.toRadians(v.rot[0] + swayPitch + bobPitch)));
        float s = v.scale * 0.001F;
        ps.scale(s, s, s);
        GunRenderer.render(ps, buffers, light, model, pose, true, GunPbr.active());
        ps.popPose();
    }

    /** Guns without a 3D model: draw the item model, moved to the screen centre while aiming. */
    public void renderFallback(Minecraft mc, Player player, ItemStack stack,
                               com.mojang.blaze3d.vertex.PoseStack ps,
                               net.minecraft.client.renderer.MultiBufferSource buffers,
                               int light, float partial) {
        float now = now(mc, partial);
        float dt = lastNow < 0F ? 0F : Mth.clamp(now - lastNow, 0F, 0.1F);
        lastNow = now;
        float follow = 1F - (float) Math.exp(-dt * BLEND_RATE);
        adsT += ((adsHeld ? 1F : 0F) - adsT) * follow;
        float sprintTarget = player.isSprinting() ? 1F : 0F;
        sprintT += (sprintTarget - sprintT) * follow;
        float a = getAdsProgress();
        float kick = Math.max(0F, 1F - (now - fireStart) * 9F);
        ps.pushPose();
        ps.translate(Mth.lerp(a, 0.52F, 0.0F), Mth.lerp(a, -0.46F, -0.2F) - 0.25F * sprintT,
                Mth.lerp(a, -0.78F, -0.45F) + 0.08F * kick);
        ps.mulPose(com.mojang.math.Axis.YP.rotationDegrees(Mth.lerp(a, -12F, 0F) + 25F * sprintT));
        ps.mulPose(com.mojang.math.Axis.XP.rotationDegrees(-6F * kick));
        ps.scale(1.6F, 1.6F, 1.6F);
        mc.getItemRenderer().renderStatic(player, stack,
                net.minecraft.world.item.ItemDisplayContext.FIRST_PERSON_RIGHT_HAND, false, ps, buffers,
                mc.level, light, net.minecraft.client.renderer.texture.OverlayTexture.NO_OVERLAY, 0);
        ps.popPose();
    }

    public float zoomFactor() {
        return Mth.lerp(getAdsProgress(), 1F, 0.8F);
    }
}
