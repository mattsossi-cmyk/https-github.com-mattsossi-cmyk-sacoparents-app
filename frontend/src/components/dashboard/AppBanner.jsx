import { ExternalLink } from "lucide-react";
import { APP_SITE, ShareAppButton } from "@/components/ShareApp";

const QR = `${process.env.REACT_APP_BACKEND_URL}/api/share/sacoparents/qr.png`;

// Tall companion-app banner for the far-right column at the top of the dashboard (~5in / 480px on desktop).
export const AppBanner = () => (
  <aside className="relative overflow-hidden rounded-2xl bg-[#3D1A78] text-white shadow-lg lg:min-h-[480px] flex flex-col" data-testid="sacoparents-app-banner">
    <div className="absolute inset-x-0 top-0 h-1.5 bg-[#F5B52E]" aria-hidden="true" />
    <div className="p-5 flex flex-col gap-4 flex-1">
      <div className="flex items-center gap-4">
        <img src="/sacoparents-app-logo.png" alt="SA CoParents app logo" width={72} height={72} className="h-[72px] w-[72px] rounded-2xl shadow-md shrink-0" data-testid="sacoparents-app-logo" />
        <div className="min-w-0">
          <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#F5B52E]">Companion app</p>
          <h2 className="text-xl font-semibold leading-tight">SA CoParents</h2>
          <p className="text-sm text-white/80 leading-snug">For parents, on their phone</p>
        </div>
      </div>
      <p className="text-base font-semibold leading-snug text-[#F5B52E]" data-testid="sacoparents-app-tagline">Begin with reflection. Build alignment. Create better agreements.</p>
      <ul className="space-y-1 text-[13px] leading-snug text-white/90">
        {["Reflect on the child's needs before talking", "See where both parents already align", "Turn differences into workable agreements"].map((t) => (
          <li key={t} className="flex gap-2"><span className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-full bg-[#F5B52E]" aria-hidden="true" />{t}</li>
        ))}
      </ul>
      <div className="flex items-center gap-4 rounded-xl bg-white p-3 text-[#1F2A44]" data-testid="sacoparents-app-qr">
        <img src={QR} alt="QR code that opens sacoparentsapp.online" width={96} height={96} className="h-24 w-24 shrink-0 rounded-md" />
        <div className="text-sm leading-snug"><p className="font-semibold">Scan to open on a phone</p><p className="text-xs text-[#1F2A44]/70 mt-1">Point the camera at the code, or share the link below.</p></div>
      </div>
      <div className="mt-auto flex flex-col gap-2">
        <a href={APP_SITE} target="_blank" rel="noopener noreferrer" className="inline-flex items-center justify-center gap-2 rounded-full bg-white px-4 py-2.5 text-sm font-bold text-[#3D1A78] transition-transform hover:-translate-y-0.5" data-testid="sacoparents-app-open">
          Open the app <ExternalLink className="h-4 w-4" />
        </a>
        <ShareAppButton label="Share with a parent" testId="sacoparents-app-share" className="inline-flex items-center justify-center gap-1 rounded-full border border-white/40 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-white/10" />
        <p className="text-center text-xs text-white/70">sacoparentsapp.online · free for parents</p>
      </div>
    </div>
  </aside>
);
