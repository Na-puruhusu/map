package com.napuruhusu.ww2arms.item;

import com.napuruhusu.ww2arms.Ww2Arms;
import com.napuruhusu.ww2arms.client.GunClientExtensions;
import com.napuruhusu.ww2arms.network.GunShotPacket;
import com.napuruhusu.ww2arms.network.ModNetwork;
import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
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
import net.minecraftforge.client.extensions.common.IClientItemExtensions;
import net.minecraftforge.network.PacketDistributor;

import javax.annotation.Nullable;
import java.util.List;
import java.util.function.Consumer;
import java.util.function.Supplier;

/**
 * Hitscan infantry gun with a magazine. All gameplay state lives in the stack's NBT so it
 * survives dropping, chests and relogging, and is synced to the client by the normal
 * inventory sync:
 * <ul>
 *   <li>{@code Ammo}      rounds in the magazine</li>
 *   <li>{@code ReloadEnd} game time at which a running reload completes (absent = none)</li>
 *   <li>{@code NextShot}  game time at which the next shot is allowed</li>
 * </ul>
 * Input arrives from the client as {@code GunInputPacket}; the server decides everything.
 */
public class GunItem extends Item {
    public static final String TAG_AMMO = "Ammo";
    public static final String TAG_RELOAD_END = "ReloadEnd";
    public static final String TAG_NEXT_SHOT = "NextShot";

    /** Spread multiplier while aiming down the sights. */
    private static final double ADS_SPREAD_FACTOR = 0.15D;
    /** Players within this many blocks of a shot get the shot packet (and may hear it). */
    private static final double SHOT_BROADCAST_RADIUS = 512.0D;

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

    public Item getAmmoItem() {
        return ammo.get();
    }

    // ------------------------------------------------------------------ NBT helpers

    public static int getAmmo(ItemStack stack) {
        CompoundTag tag = stack.getTag();
        return tag == null ? 0 : tag.getInt(TAG_AMMO);
    }

    public static boolean isReloading(ItemStack stack, long gameTime) {
        CompoundTag tag = stack.getTag();
        return tag != null && tag.contains(TAG_RELOAD_END) && tag.getLong(TAG_RELOAD_END) > gameTime;
    }

    @Override
    public ItemStack getDefaultInstance() {
        ItemStack stack = super.getDefaultInstance();
        stack.getOrCreateTag().putInt(TAG_AMMO, def.magazine());
        return stack;
    }

    /** Keep the stack "the same" when only the NBT changes, so nothing flickers. */
    @Override
    public boolean shouldCauseReequipAnimation(ItemStack oldStack, ItemStack newStack, boolean slotChanged) {
        return slotChanged;
    }

    @Override
    public boolean shouldCauseBlockBreakReset(ItemStack oldStack, ItemStack newStack) {
        return false;
    }

    // ------------------------------------------------------------------ server logic

    /** Called from the network handler (server thread). */
    public void serverFire(ServerPlayer player, ItemStack stack, boolean ads) {
        Level level = player.level();
        long now = level.getGameTime();
        CompoundTag tag = stack.getOrCreateTag();
        if (isReloading(stack, now) || tag.getLong(TAG_NEXT_SHOT) > now || player.isSpectator()) {
            return;
        }
        int rounds = tag.getInt(TAG_AMMO);
        if (rounds <= 0) {
            return;
        }
        tag.putInt(TAG_AMMO, rounds - 1);
        tag.putLong(TAG_NEXT_SHOT, now + def.cycleTicks());

        RandomSource random = level.getRandom();
        double spread = def.spread() * (ads ? ADS_SPREAD_FACTOR : 1.0D);
        Vec3 start = player.getEyePosition();
        Vec3 dir = player.getLookAngle().add(
                (random.nextDouble() - 0.5D) * 2.0D * spread,
                (random.nextDouble() - 0.5D) * 2.0D * spread,
                (random.nextDouble() - 0.5D) * 2.0D * spread).normalize();
        Vec3 end = start.add(dir.scale(def.range()));

        // The ray stops at the first solid block.
        BlockHitResult blockHit = level.clip(new ClipContext(start, end,
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        Vec3 limit = blockHit.getType() != HitResult.Type.MISS ? blockHit.getLocation() : end;

        AABB searchBox = player.getBoundingBox().expandTowards(limit.subtract(start)).inflate(1.0D);
        EntityHitResult entityHit = ProjectileUtil.getEntityHitResult(level, player, start, limit,
                searchBox, e -> !e.isSpectator() && e.isPickable());

        byte hitType = 0;
        double length = def.range();
        if (blockHit.getType() != HitResult.Type.MISS) {
            hitType = 1;
            length = start.distanceTo(blockHit.getLocation());
        }
        if (entityHit != null) {
            hitType = 2;
            length = start.distanceTo(entityHit.getLocation());
            Entity target = entityHit.getEntity();
            target.hurt(level.damageSources().playerAttack(player), def.damage());
        }

        // Everyone nearby hears and sees the shot; the shooter's own client already played it.
        Vec3 muzzle = start.add(dir.scale(0.9D)).subtract(0.0D, 0.12D, 0.0D);
        GunShotPacket packet = new GunShotPacket(player.getId(), GunDefs.indexOf(def.id()),
                muzzle.x, muzzle.y, muzzle.z, (float) dir.x, (float) dir.y, (float) dir.z,
                (float) length, hitType);
        ModNetwork.CHANNEL.send(PacketDistributor.NEAR.with(() -> new PacketDistributor.TargetPoint(
                muzzle.x, muzzle.y, muzzle.z, SHOT_BROADCAST_RADIUS, level.dimension())), packet);

        if (level instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ParticleTypes.SMOKE, muzzle.x, muzzle.y, muzzle.z,
                    4, 0.03D, 0.03D, 0.03D, 0.01D);
        }
    }

    /** Called from the network handler (server thread). */
    public void serverStartReload(ServerPlayer player, ItemStack stack) {
        Level level = player.level();
        long now = level.getGameTime();
        CompoundTag tag = stack.getOrCreateTag();
        if (isReloading(stack, now) || tag.getLong(TAG_NEXT_SHOT) > now
                || tag.getInt(TAG_AMMO) >= def.magazine() || player.isSpectator()) {
            return;
        }
        if (!player.getAbilities().instabuild && countAmmo(player) <= 0) {
            return;
        }
        tag.putLong(TAG_RELOAD_END, now + def.reloadTicks());
    }

    private int countAmmo(Player player) {
        Inventory inv = player.getInventory();
        Item ammoItem = ammo.get();
        int total = 0;
        for (int i = 0; i < inv.getContainerSize(); i++) {
            ItemStack s = inv.getItem(i);
            if (s.is(ammoItem)) {
                total += s.getCount();
            }
        }
        return total;
    }

    private int takeAmmo(Player player, int wanted) {
        Inventory inv = player.getInventory();
        Item ammoItem = ammo.get();
        int taken = 0;
        for (int i = 0; i < inv.getContainerSize() && taken < wanted; i++) {
            ItemStack s = inv.getItem(i);
            if (s.is(ammoItem)) {
                int n = Math.min(s.getCount(), wanted - taken);
                s.shrink(n);
                taken += n;
            }
        }
        return taken;
    }

    @Override
    public void inventoryTick(ItemStack stack, Level level, Entity entity, int slot, boolean selected) {
        if (level.isClientSide || !(entity instanceof ServerPlayer player)) {
            return;
        }
        CompoundTag tag = stack.getTag();
        if (tag == null || !tag.contains(TAG_RELOAD_END)) {
            return;
        }
        if (!selected) { // switched away: the reload is cancelled
            tag.remove(TAG_RELOAD_END);
            return;
        }
        if (level.getGameTime() < tag.getLong(TAG_RELOAD_END)) {
            return;
        }
        tag.remove(TAG_RELOAD_END);
        int missing = def.magazine() - tag.getInt(TAG_AMMO);
        int loaded = player.getAbilities().instabuild ? missing : takeAmmo(player, missing);
        tag.putInt(TAG_AMMO, tag.getInt(TAG_AMMO) + loaded);
    }

    /** Guns are used through packets; a plain right click does nothing. */
    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        return InteractionResultHolder.fail(player.getItemInHand(hand));
    }

    // ------------------------------------------------------------------ client hooks

    @Override
    public void initializeClient(Consumer<IClientItemExtensions> consumer) {
        consumer.accept(GunClientExtensions.create());
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        tooltip.add(Component.translatable(def.nation().getTranslationKey()).withStyle(ChatFormatting.GRAY));
        tooltip.add(Component.translatable("tooltip." + Ww2Arms.MODID + ".damage",
                String.format("%.1f", def.damage() / 2.0F)).withStyle(ChatFormatting.DARK_GREEN));
        tooltip.add(Component.translatable("tooltip." + Ww2Arms.MODID + ".magazine",
                getAmmo(stack), def.magazine()).withStyle(ChatFormatting.GOLD));
        tooltip.add(Component.translatable("item." + Ww2Arms.MODID + "." + def.ammoId())
                .withStyle(ChatFormatting.DARK_GRAY));
    }
}
