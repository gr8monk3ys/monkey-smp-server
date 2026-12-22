// What this server loads: Fabric's mods, or Paper's plugins (Season 1). The panel says which in /api/me's server_type
// (tools/staff_apex.py, kind); the Mods and Mod settings tabs take their words from here.
import { useSession } from "./session";

export interface Addons {
  paper: boolean;
  /** One of them, in a sentence. */
  one: string;
  /** The heading of the Mods tab, and what it is about. */
  title: string;
  /** The heading of the Mod settings tab. */
  settings: string;
  loader: string;
  /** Where the jars are, and where the ones taken out go. */
  folder: string;
  removed: string;
}

const MODS: Addons = {
  paper: false, one: "mod", title: "Mods", settings: "Mod settings", loader: "Fabric", folder: "mods", removed: "mods-removed/",
};
const PLUGINS: Addons = {
  paper: true, one: "plugin", title: "Plugins", settings: "Plugin settings", loader: "Paper", folder: "plugins", removed: "plugins-removed/",
};

export const addonsOf = (serverType: unknown): Addons => (serverType === "paper" ? PLUGINS : MODS);
export const useAddons = (): Addons => addonsOf(useSession().me?.server_type);
