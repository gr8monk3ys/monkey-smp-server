package monkey.film;

import net.fabricmc.api.ClientModInitializer;

public final class Film implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        System.out.println("[film] camera loaded");
    }
}
