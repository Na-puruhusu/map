package com.napuruhusu.ww2arms.network;

import com.napuruhusu.ww2arms.item.GunItem;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.network.NetworkEvent;

import java.util.function.Supplier;

/** Client -> server: the player pulled the trigger or pressed reload while holding a gun. */
public record GunInputPacket(Action action, boolean ads) {

    public enum Action {
        FIRE,
        RELOAD
    }

    public void encode(FriendlyByteBuf buf) {
        buf.writeEnum(action);
        buf.writeBoolean(ads);
    }

    public static GunInputPacket decode(FriendlyByteBuf buf) {
        return new GunInputPacket(buf.readEnum(Action.class), buf.readBoolean());
    }

    public void handle(Supplier<NetworkEvent.Context> supplier) {
        NetworkEvent.Context ctx = supplier.get();
        ctx.enqueueWork(() -> {
            ServerPlayer player = ctx.getSender();
            if (player == null) {
                return;
            }
            ItemStack stack = player.getMainHandItem();
            if (!(stack.getItem() instanceof GunItem gun)) {
                return;
            }
            switch (action) {
                case FIRE -> gun.serverFire(player, stack, ads);
                case RELOAD -> gun.serverStartReload(player, stack);
            }
        });
        ctx.setPacketHandled(true);
    }
}
