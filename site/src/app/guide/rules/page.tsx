import { guideMetadata, GuidePage } from "@/components/guide-page";
import Rulebook from "@/content/guide/rulebook.mdx";

export const metadata = guideMetadata("/guide/rules");

export default function RulesPage() {
  // The rulebook is docs/relaunch/rules.md word for word, from its short version on (tools/site_links.py copies it).
  return (
    <GuidePage href="/guide/rules">
      <div className="prose"><Rulebook /></div>
    </GuidePage>
  );
}
