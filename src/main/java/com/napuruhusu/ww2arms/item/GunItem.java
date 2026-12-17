package com.napuruhusu.ww2arms.item;

import com.napuruhusu.ww2arms.Ww2Arms;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

import javax.annotation.Nullable;
import java.util.List;
import java.util.function.Supplier;

/**
 * Hitscan infantry gun. Right click fires one round, consuming one cartridge
 * from the inventory (creative mode does not consume). All gameplay logic runs on
 * the server, so no custom network packets are needed yet.
 */
public class GunItem extends Item {
    private final GunDef def;
    private final Supplier<Item> ammo;

    public GunItem(Properties properties, GunDef def, Supplier<Item> ammo) {
        super(properties);
        this.def = def;
        this.ammo = ammo;
    }

    public GunDef getDef() {
        return def;
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack gun = player.getItemInHand(hand);
        if (player.getCooldowns().isOnCooldown(this)) {
            return InteractionResultHolder.fail(gun);
        }

        boolean creative = player.getAbilities().instabuild;
        int ammoSlot = creative ? -1 : findAmmoSlot(player);
        if (!creative && ammoSlot < 0) {
            if (!level.isClientSide) {
                level.playSound(null, player.getX(), player.getY(), player.getZ(),
                        SoundEvents.DISPENSER_FAIL, SoundSource.PLAYERS, 0.6F, 1.4F);
            }
            return InteractionResultHolder.fail(gun);
        }

        if (!level.isClientSide) {
            fire(level, player);
            if (!creative) {
                player.getInventory().getItem(ammoSlot).shrink(1);
            }
        }
        player.getCooldowns().addCooldown(this, def.cooldownTicks());
        return InteractionResultHolder.sidedSuccess(gun, level.isClientSide());
    }

    private int findAmmoSlot(Player player) {
        Inventory inv = player.getInventory();
        Item ammoItem = ammo.get();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack stack = inv.getItem(i);
            if (!stack.isEmpty() && stack.is(ammoItem)) {
                return i;
            }
        }
        return -1;
    }

    private void fire(Level level, Player player) {
        RandomSource random = level.getRandom();
        Vec3 start = player.getEyePosition();
        Vec3 look = player.getLookAngle();
        Vec3 dir = look.add(
                (random.nextDouble() - 0.5D) * 2.0D * def.spread(),
                (random.nextDouble() - 0.5D) * 2.0D * def.spread(),
                (random.nextDouble() - 0.5D) * 2.0D * def.spread()).normalize();
        Vec3 end = start.add(dir.scale(def.range()));

        // Stop the ray at the first solid block.
        BlockHitResult blockHit = level.clip(new ClipContext(start, end,
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        Vec3 limit = blockHit.getType() != HitResult.Type.MISS ? blockHit.getLocation() : end;

        AABB searchBox = player.getBoundingBox().expandTowards(limit.subtract(start)).inflate(1.0D);
        EntityHitResult entityHit = ProjectileUtil.getEntityHitResult(level, player, start, limit,
                searchBox, e -> !e.isSpectator() && e.isPickable());

        level.playSound(null, player.getX(), player.getY(), player.getZ(),
                SoundEvents.GENERIC_EXPLODE, SoundSource.PLAYERS, 0.4F, 2.0F);

        if (entityHit != null) {
            entityHit.getEntity().hurt(level.damageSources().playerAttack(player), def.damage());
        }

        if (level instanceof ServerLevel serverLevel) {
            Vec3 muzzle = start.add(dir.scale(1.0D));
            serverLevel.sendParticles(ParticleTypes.SMOKE, muzzle.x, muzzle.y - 0.1D, muzzle.z,
                    3, 0.02D, 0.02D, 0.02D, 0.01D);
        }
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable(def.nation().getTranslationKey()).withStyle(ChatFormatting.GRAY));
        tooltip.add(Component.translatable("tooltip." + Ww2Arms.MODID + ".damage",
                String.format("%.1f", def.damage() / 2.0F)).withStyle(ChatFormatting.DARK_GREEN));
        tooltip.add(Component.translatable("item." + Ww2Arms.MODID + "." + def.ammoId())
                .withStyle(ChatFormatting.DARK_GRAY));
    }
}
