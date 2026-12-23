package monkey.film.mixin;

import monkey.film.Film;
import net.minecraft.client.DeltaTracker;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** While filming, every frame is exactly a third of a tick, however long it took to draw: 60 even frames a second. */
@Mixin(DeltaTracker.Timer.class)
abstract class TimerMixin {
    @Shadow private float deltaTicks;
    @Shadow private float deltaTickResidual;
    @Shadow private float realtimeDeltaTicks;

    @Inject(method = "advanceGameTime(J)I", at = @At("HEAD"), cancellable = true)
    private void film(long now, CallbackInfoReturnable<Integer> cir) {
        if (!Film.rolling()) return;
        deltaTicks = 1f / 3f;
        boolean tick = Film.nextFrameTicks();
        deltaTickResidual = Film.partial();
        cir.setReturnValue(tick ? 1 : 0);
    }

    @Inject(method = "advanceRealTime(J)V", at = @At("TAIL"))
    private void filmReal(long now, CallbackInfo ci) {
        if (Film.rolling()) realtimeDeltaTicks = 1f / 3f;
    }
}
