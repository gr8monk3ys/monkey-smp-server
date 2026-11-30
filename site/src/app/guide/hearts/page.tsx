import { guideMetadata, GuidePage } from "@/components/guide-page";
import Hearts from "@/content/guide/hearts.mdx";

export const metadata = guideMetadata("/guide/hearts");

export default function HeartsPage() {
  return (
    <GuidePage href="/guide/hearts">
      <div className="prose"><Hearts /></div>
    </GuidePage>
  );
}
