package com.napuruhusu.ww2arms.network;

import com.napuruhusu.ww2arms.client.BallisticAudio;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkEvent;

import java.util.function.Supplier;

/**
 * Server -> nearby clients: a shot was fired. Everything the listener needs to compute when
 * the report and the bullet crack arrive, how they sound and where the bullet landed.
 *
 * @param shooterId entity id of the shooter (that client already played its own shot)
 * @param gunIndex  index into GunDefs.GUNS
 * @param hitType   0 = nothing hit within range, 1 = block, 2 = entity
 * @param length    distance from the muzzle to the end of the bullet path, in blocks
 */
public record GunShotPacket(int shooterId, int gunIndex, double x, double y, double z,
                            float dx, float dy, float dz, float length, byte hitType) {

    public void encode(FriendlyByteBuf buf) {
        buf.writeVarInt(shooterId);
        buf.writeVarInt(gunIndex);
        buf.writeDouble(x);
        buf.writeDouble(y);
        buf.writeDouble(z);
        buf.writeFloat(dx);
        buf.writeFloat(dy);
        buf.writeFloat(dz);
        buf.writeFloat(length);
        buf.writeByte(hitType);
    }

    public static GunShotPacket decode(FriendlyByteBuf buf) {
        return new GunShotPacket(buf.readVarInt(), buf.readVarInt(), buf.readDouble(), buf.readDouble(),
                buf.readDouble(), buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readFloat(),
                buf.readByte());
    }

    public void handle(Supplier<NetworkEvent.Context> supplier) {
        NetworkEvent.Context ctx = supplier.get();
        ctx.enqueueWork(() ->
                DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> BallisticAudio.onShot(this)));
        ctx.setPacketHandled(true);
    }
}
