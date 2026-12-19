package com.napuruhusu.ww2arms.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.texture.OverlayTexture;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Draws a gun model with a pose. The caller sets up the PoseStack so that one model unit
 * (millimetre) is already scaled to blocks. Bone transform (identical to tools/gunlib.py):
 * M = M_parent * T(pivot + pos) * Rz * Ry * Rx * S(scale) * T(-pivot).
 */
public final class GunRenderer {
    private GunRenderer() {
    }

    public static void render(PoseStack poseStack, MultiBufferSource buffers, int light,
                              GunModelData model, GunPose pose, boolean withArms) {
        render(poseStack, buffers, light, model, pose, withArms, false);
    }

    /** {@code pbr}: draw with the PBR shader (first person only); the tangent goes in the vertex colour. */
    public static void render(PoseStack poseStack, MultiBufferSource buffers, int light,
                              GunModelData model, GunPose pose, boolean withArms, boolean pbr) {
        int n = model.bones.size();
        Matrix4f[] mats = new Matrix4f[n];
        boolean[] visible = new boolean[n];
        for (int i = 0; i < n; i++) {
            GunModelData.Bone b = model.bones.get(i);
            float sx = pose.scale[i * 3];
            float sy = pose.scale[i * 3 + 1];
            float sz = pose.scale[i * 3 + 2];
            boolean parentVisible = b.parent < 0 || visible[b.parent];
            boolean selfVisible = Math.abs(sx) > 1e-4F && Math.abs(sy) > 1e-4F && Math.abs(sz) > 1e-4F;
            visible[i] = parentVisible && selfVisible && (withArms || !b.arm);

            Matrix4f m = b.parent < 0 ? new Matrix4f() : new Matrix4f(mats[b.parent]);
            m.translate(b.px + pose.pos[i * 3], b.py + pose.pos[i * 3 + 1], b.pz + pose.pos[i * 3 + 2])
                    .rotateZ((float) Math.toRadians(pose.rot[i * 3 + 2]))
                    .rotateY((float) Math.toRadians(pose.rot[i * 3 + 1]))
                    .rotateX((float) Math.toRadians(pose.rot[i * 3]))
                    .scale(sx, sy, sz)
                    .translate(-b.px, -b.py, -b.pz);
            mats[i] = m;
        }

        VertexConsumer vc = buffers.getBuffer(pbr ? GunPbr.type(model.texture)
                : RenderType.entityCutoutNoCull(model.texture));
        Matrix4f base = poseStack.last().pose();
        Matrix3f baseNormal = poseStack.last().normal();
        Vector3f p = new Vector3f();
        Vector3f nrm = new Vector3f();
        Vector3f vnrm = new Vector3f();
        Vector3f tan = new Vector3f();
        float invW = 1F / model.texWidth;
        float invH = 1F / model.texHeight;

        for (int i = 0; i < n; i++) {
            if (!visible[i]) {
                continue;
            }
            GunModelData.Bone b = model.bones.get(i);
            Matrix4f full = new Matrix4f(base).mul(mats[i]);
            Matrix3f normalMat = new Matrix3f(baseNormal).mul(new Matrix3f(mats[i]));
            int boneLight = b.emissive ? LightTexture.FULL_BRIGHT : light;
            for (float[] q : b.quads) {
                normalMat.transform(q[20], q[21], q[22], nrm);
                boolean smooth = q.length >= 39;
                int cr = 255;
                int cg = 255;
                int cb = 255;
                int ca = 255;
                if (pbr && smooth) {
                    normalMat.transform(q[35], q[36], q[37], tan).normalize();
                    cr = Math.round((tan.x * 0.5F + 0.5F) * 255F);
                    cg = Math.round((tan.y * 0.5F + 0.5F) * 255F);
                    cb = Math.round((tan.z * 0.5F + 0.5F) * 255F);
                    ca = q[38] > 0F ? 255 : 0;
                }
                for (int v = 0; v < 4; v++) {
                    int o = v * 5;
                    full.transformPosition(q[o], q[o + 1], q[o + 2], p);
                    Vector3f vn = nrm;
                    if (smooth) {
                        normalMat.transform(q[23 + v * 3], q[24 + v * 3], q[25 + v * 3], vnrm).normalize();
                        vn = vnrm;
                    }
                    vc.vertex(p.x, p.y, p.z)
                            .color(cr, cg, cb, ca)
                            .uv(q[o + 3] * invW, q[o + 4] * invH)
                            .overlayCoords(OverlayTexture.NO_OVERLAY)
                            .uv2(boneLight)
                            .normal(vn.x, vn.y, vn.z)
                            .endVertex();
                }
            }
        }
    }
}
