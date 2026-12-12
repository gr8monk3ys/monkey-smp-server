import { guideMetadata, GuidePage } from "@/components/guide-page";
import Claims from "@/content/guide/claims.mdx";

export const metadata = guideMetadata("/guide/claims");

export default function ClaimsPage() {
  return (
    <GuidePage href="/guide/claims">
      <div className="prose"><Claims /></div>
    </GuidePage>
  );
}
