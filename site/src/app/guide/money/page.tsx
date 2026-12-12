import { guideMetadata, GuidePage } from "@/components/guide-page";
import Money from "@/content/guide/money.mdx";

export const metadata = guideMetadata("/guide/money");

export default function MoneyPage() {
  return (
    <GuidePage href="/guide/money">
      <div className="prose"><Money /></div>
    </GuidePage>
  );
}
