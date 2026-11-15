import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Gavel, ArrowLeft, Clock, MessageSquare, X, FileSignature } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { BrandLogo } from "@/components/Brand";
import { Button } from "@/components/ui/button";
import { PacketViewer } from "@/components/PacketViewer";
import { ReferCaseForm } from "@/components/ReferCaseForm";
import { CourtThread } from "@/components/CourtThread";
import { HearingDate } from "@/components/CourtCaseCard";
import { CaseSidebar, CaseOverview, ParentStatus, ReportsAvailable, PortalCard, HowItWorks } from "@/components/JudgePortal";
import { JudgeReportGuide } from "@/components/JudgeReportGuide";
import { WorkflowGuide } from "@/components/WorkflowGuide";
import { UrgentMessages } from "@/components/UrgentMessages";
import { CourtDirectory } from "@/components/CourtDirectory";
import { SampleTour, useSampleTour, TourButton, JUDGE_TOUR } from "@/components/SampleTour";
import { JudgeWelcomeChat } from "@/components/JudgeWelcomeChat";
import { OverviewVideoCard } from "@/components/OverviewVideoCard";
import { JUDGE_WALKTHROUGH_TRANSCRIPT } from "@/data/judgeWalkthroughTranscript";
import { CourtOrderUpload } from "@/components/CourtOrderUpload";
import { OrderTimeline } from "@/components/orders/OrderTimeline";
import { ProtectiveOrderBanner } from "@/components/ProtectiveOrderBanner";
import { JudgeNotifications, JudgeBell, useJudgeNotifications } from "@/components/JudgeNotifications";
import { JudgeDigest } from "@/components/JudgeDigest";
import { ProposedOrderButton } from "@/components/court/ProposedOrderButton";
import { CourtDistrictPicker } from "@/components/court/CourtDistrictPicker";

const STATUS = {
  sent: ["New", "bg-align-yellow/30 text-yellow-900"],
  opened: ["Opened", "bg-align-blue/15 text-align-blue"],
  acknowledged: ["Acknowledged", "bg-align-green/15 text-green-900"],
  clarification_requested: ["Clarification requested", "bg-secondary text-muted-foreground"],
  revoked: ["Revoked", "bg-red-50 text-red-700"],
};

function PacketsList({ data, email, onOpen }) {
  if (data === null) return <p className="mt-4 text-muted-foreground">Loading…</p>;
  if (!data.approved) return <div className="mt-4 rounded-lg border border-align-yellow/60 bg-align-yellow/10 p-5 text-sm" data-testid="court-pending-approval"><Clock className="h-4 w-4 inline mr-1.5" /> Your court account is awaiting verification by SA CoParents. You'll receive an email when it's approved; packets addressed to your email will then appear here.</div>;
  if (data.packets.length === 0) return <p className="mt-4 text-sm text-muted-foreground" data-testid="court-packets-empty">No Court Packets have been addressed to {email} yet.</p>;
  return (
    <ul className="mt-4 divide-y divide-border rounded-lg border border-border bg-white" data-testid="court-packets-list">
      {data.packets.map((p) => {
        const [label, cls] = STATUS[p.state === "active" ? p.status : p.state] || STATUS.sent;
        const dead = p.state !== "active";
        return (
          <li key={p.id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-4" data-testid={`court-dash-packet-${p.id}`}>
            <div className="min-w-0">
              <p className="font-semibold">{p.cause_number ? `Cause No. ${p.cause_number}` : p.court_name || "Court Packet"} <span className="ml-2 text-sm font-normal text-muted-foreground">{p.subject_label}{p.case_code ? ` · ${p.case_code}` : ""} · {p.packet_label || "Joint Report"}</span></p>
              <p className="text-xs text-muted-foreground mt-0.5">From {p.professional_name} · sent {p.created_at?.slice(0, 10)} · {p.report_count} report{p.report_count === 1 ? "" : "s"} · {dead ? p.state : `expires ${p.expires_at?.slice(0, 10)}`}</p>
            </div>
            <div className="flex items-center gap-2">
              <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${cls}`} data-testid={`court-dash-status-${p.id}`}>{label}</span>
              <Button size="sm" disabled={dead} onClick={() => onOpen(p)} data-testid={`court-dash-open-${p.id}`}>Open</Button>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

// Digital Order of Referral for this case: link to the signed order, or "Start Order of Referral" for Bexar courts (prefilled from the case).
function ReferralOrderLink({ x, onRefresh }) {
  const { user } = useAuth();
  const nav = useNavigate();
  const [busy, setBusy] = useState(false);
  const isBexar = Boolean(user?.profile?.judicial_district);
  const ro = x.referral_order;
  const start = async () => {
    setBusy(true);
    try { const { data } = await api.post("/court-dashboard/referral-orders", { case_id: x.id }); nav(`/court/referral-orders/${data.id}`); }
    catch (e) { toast.error(formatApiError(e)); setBusy(false); }
  };
  if (ro && !ro.voided_at) {
    return (
      <div className="flex flex-wrap items-center gap-2 rounded-lg border border-brand-purple/30 bg-brand-purple/5 px-4 py-3 text-sm" data-testid={`court-referral-order-${x.id}`}>
        <span className="font-semibold">Digital Order of Referral signed by {ro.signed_by} on {ro.signed_at?.slice(0, 10)}{ro.filed_date ? ` · filed ${ro.filed_date}` : ""}</span>
        <a href={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/referral-orders/${ro.order_id}/document`} target="_blank" rel="noreferrer" className="font-semibold text-brand-purple underline" data-testid={`court-referral-order-doc-${x.id}`}>Open signed order</a>
        <Link to={`/court/referral-orders/${ro.order_id}`} className="text-xs font-semibold text-brand-purple underline" data-testid={`court-referral-order-manage-${x.id}`}>Filing / void</Link>
        <span className="font-mono text-[10px] text-muted-foreground">SHA-256 {ro.sha256?.slice(0, 12)}…</span>
      </div>
    );
  }
  if (!isBexar || x.status === "declined") return null;
  return <Button variant="outline" size="sm" onClick={start} disabled={busy} className="gap-1.5" data-testid={`court-start-referral-order-${x.id}`}><FileSignature className="h-4 w-4" /> Start Order of Referral from this case</Button>;
}


function CaseDetail({ x, onHearingSaved, onRefresh }) {
  const [d, setD] = useState(null);
  const [thread, setThread] = useState(false);
  useEffect(() => { setD(null); setThread(false); api.get(`/court-dashboard/cases/${x.id}`).then((r) => setD(r.data)).catch(() => setD({})); }, [x.id]);
  return (
    <section className="space-y-6" data-testid={`court-case-detail-${x.id}`}>
      {x.protective_order && <ProtectiveOrderBanner testId={`court-protective-banner-${x.id}`} />}
      <CaseOverview x={x} d={d} hearing={<HearingDate x={x} onSaved={onHearingSaved} />} />
      <ParentStatus x={x} d={d} />
      <ReportsAvailable x={x} d={d} />
      <ReferralOrderLink x={x} onRefresh={onRefresh} />
      {x.filed_report && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-align-green/40 bg-align-green/10 px-4 py-3 text-sm" data-testid={`court-filed-report-${x.id}`}>
          <span className="font-semibold">Final report filed by {x.professional_name} on {x.filed_report.filed_at?.slice(0, 10)}:</span>
          <a href={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/referrals/${x.id}/filed-report`} target="_blank" rel="noreferrer" className="font-semibold text-brand-purple underline" data-testid={`court-filed-report-link-${x.id}`}>{x.filed_report.filename}</a>
          <span className="text-xs text-muted-foreground">· {x.filed_report.size < 1024 ? "<1" : (x.filed_report.size / 1024).toFixed(0)} KB</span>
          {x.filed_report.receipt && <a href={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/referrals/${x.id}/filing-receipt`} target="_blank" rel="noreferrer" className="rounded-full border border-align-green/60 bg-white px-3 py-0.5 text-xs font-semibold text-green-900 hover:bg-align-green/20" data-testid={`court-filing-receipt-${x.id}`}>Filing receipt (PDF)</a>}
        </div>
      )}
      <PortalCard title="Signed Court Order & Instructions" testId={`court-order-card-${x.id}`}>
        <CourtOrderUpload referral={x} onChange={onRefresh} />
      </PortalCard>
      <JudgeReportGuide />
      <PortalCard title="Professional Communication" testId="court-communication">
        <div className="rounded-xl bg-brand-purple/5 p-4"><p className="text-sm text-foreground/80">Secure case communication is limited to case status, report delivery, requests for additional information, and administrative court–professional matters.</p></div>
        <div className="mt-4 flex flex-wrap gap-3">
          <Button onClick={() => setThread((v) => !v)} className="bg-brand-purple text-white hover:bg-brand-purple/90" data-testid="court-message-pro-btn"><MessageSquare className="h-4 w-4 mr-1" /> {thread ? "Hide thread" : "Message Assigned Professional"}</Button>
          <Button variant="outline" asChild data-testid="court-comm-summary-btn"><Link to={`/court/case/${x.id}#thread`}>View Communication Summary</Link></Button>
        </div>
        {thread && <div className="mt-4" data-testid="court-inline-thread"><CourtThread baseUrl={`/court-dashboard/cases/${x.id}`} side="court" /></div>}
      </PortalCard>
      <OrderTimeline baseUrl={`/court-dashboard/cases/${x.id}`} testId={`court-timeline-${x.id}`} refreshKey={`${x.status}|${x.filed_report?.filed_at}|${x.court_order_pdf?.uploaded_at}|${x.instructions_updated_at}`} />
    </section>
  );
}

export default function CourtDashboard() {
  const { user, logout } = useAuth();
  const isBexar = Boolean(user?.profile?.judicial_district);
  const [data, setData] = useState(null);
  const [refs, setRefs] = useState(null);
  const [showRefer, setShowRefer] = useState(false);
  const [sentCase, setSentCase] = useState(null);
  const [selected, setSelected] = useState(null);
  const [search, setSearch] = useState("");
  const [active, setActive] = useState(null);
  const [packet, setPacket] = useState(null);

  const load = () => {
    api.get("/court-dashboard/packets").then((r) => setData(r.data)).catch(() => setData({ approved: false, packets: [] }));
    api.get("/court-dashboard/referrals").then((r) => { setRefs(r.data); setSelected((s) => s || r.data[0]?.id || null); }).catch(() => setRefs([]));
  };
  useEffect(() => { load(); }, []);

  const open = (p) => { setActive(p.id); setPacket(null); api.get(`/court-dashboard/packets/${p.id}`).then((r) => setPacket(r.data)).catch(() => setActive(null)); };
  const back = () => { setActive(null); setPacket(null); load(); };
  const current = (refs || []).find((x) => x.id === selected);
  const onHearingSaved = (hd) => setRefs((rs) => rs.map((x) => (x.id === selected ? { ...x, hearing_date: hd } : x)));
  const tour = useSampleTour(Boolean(data?.approved && refs && !active), `judge-tour-${user?.id || "anon"}`);
  useEffect(() => { if (new URLSearchParams(window.location.search).get("tour") === "1" && data?.approved && refs) tour.start(); }, [data?.approved, refs]); // eslint-disable-line react-hooks/exhaustive-deps
  const [greetHidden, setGreetHidden] = useState(() => Boolean(localStorage.getItem(`judge-greet-${user?.id || "anon"}`)));
  const hideGreet = () => { localStorage.setItem(`judge-greet-${user?.id || "anon"}`, "1"); setGreetHidden(true); };
  const hearingNote = (() => {
    const today = new Date().toISOString().slice(0, 10);
    const up = (refs || []).filter((x) => x.hearing_date && x.hearing_date >= today).sort((a, b) => a.hearing_date.localeCompare(b.hearing_date))[0];
    if (!up) return null;
    const days = Math.round((new Date(up.hearing_date) - new Date(today)) / 86400000);
    const when = days === 0 ? "today" : days === 1 ? "tomorrow" : `in ${days} days`;
    return `Your next Align hearing is ${when} (${up.hearing_date}${up.cause_number ? ` · Cause No. ${up.cause_number}` : ""}).`;
  })();
  const tourSteps = JUDGE_TOUR.filter((s) => s.id !== "court-case-search" || (refs || []).length > 0);
  const notifications = useJudgeNotifications(Boolean(data?.approved));
  const openCaseFromNotification = (rid) => {
    setActive(null); setPacket(null); setSelected(rid); load();
    setTimeout(() => (document.querySelector(`[data-testid="court-case-detail-${rid}"]`) || document.querySelector('[data-testid="court-portal-grid"]'))?.scrollIntoView({ behavior: "smooth", block: "start" }), 250);
  };

  return (
    <div className="min-h-screen bg-background" data-testid="court-dashboard">
      <header className="border-b border-border bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
          <div><BrandLogo size="text-xl" /><p className="mt-1 text-xs font-semibold uppercase tracking-widest text-accent flex items-center gap-1.5"><Gavel className="h-3.5 w-3.5" /> Judicial Case Review Portal</p></div>
          <div className="flex flex-wrap items-center gap-2 text-sm sm:gap-3">{data?.approved && <JudgeBell notifications={notifications} onOpenCase={openCaseFromNotification} />}{data?.approved && !active && <TourButton onClick={tour.start} testId="judge-tour-start-btn" />}<span className="text-muted-foreground hidden sm:inline" data-testid="court-dashboard-user">{user?.name}</span><Button size="sm" variant="outline" onClick={logout} data-testid="court-logout-btn">Sign out</Button></div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-8">
        {tour.open && !active && <SampleTour steps={tourSteps} storageKey={`judge-tour-${user?.id || "anon"}`} onDone={tour.close} label="Judicial Portal tour" prefix="judge-tour" />}
        {!active && data?.approved && <JudgeNotifications notifications={notifications} onOpenCase={openCaseFromNotification} />}
        {!active && data?.approved && (
          <section className="mb-6 rounded-lg border border-border bg-white px-5 py-4" data-testid="referral-orders-card">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-brand-purple">Orders of Referral · Bexar County</p>
                <p className="mt-1 text-sm text-muted-foreground">{isBexar ? "Fill in, preview and sign the digital Order of Referral to SA CoParents Align; signing opens the case for the appointed professional." : "The digital Order of Referral is available to the 14 Bexar County family district courts. Choose your court to unlock it; every court can open and share the blank proposed order."}</p>
              </div>
              <CourtDistrictPicker />
            </div>
            <div className="mt-3"><ProposedOrderButton isBexarCourt={isBexar} /></div>
          </section>
        )}
        {!active && data?.approved && (refs || []).length > 0 && <JudgeDigest onOpenCase={openCaseFromNotification} refreshKey={`${(refs || []).length}|${notifications.unread.length}`} />}
        {!active && !greetHidden && (
          <div className="relative mb-6" data-testid="judge-greeting-wrap">
            <JudgeWelcomeChat kind="judge" name={user?.name} note={hearingNote} className="" onTour={tour.start} onEnter={() => { hideGreet(); document.querySelector('[data-testid="refer-case-toggle-btn"], [data-testid="court-empty-state"]')?.scrollIntoView({ behavior: "smooth", block: "center" }); }} />
            <button type="button" onClick={hideGreet} className="absolute right-2 top-2 rounded-md p-1 text-muted-foreground hover:bg-white" aria-label="Dismiss greeting" data-testid="judge-greeting-dismiss"><X className="h-4 w-4" /></button>
          </div>
        )}
        {!active && (
          <OverviewVideoCard
            video="judge-walkthrough" page="court-dashboard" testIdPrefix="judge-walkthrough"
            src="/judge-walkthrough.mp4" poster="/judge-walkthrough-poster.jpg" captions={`${process.env.REACT_APP_BACKEND_URL}/api/media/captions/judge-walkthrough.vtt`} transcript={JUDGE_WALKTHROUGH_TRANSCRIPT}
            title="How to submit a case to your SA CoParents professional"
            blurb="A narrated, captioned walkthrough of the Judicial Portal: sign in, choose the professional, enter the case, pick the assessments, add the parents and send. Under two minutes."
          />
        )}
        <div className="mb-6" data-testid="judge-workflow-guide"><WorkflowGuide kind="judge" /></div>
        <UrgentMessages onOpen={(refId) => { setActive(null); setSelected(refId); window.location.hash = "thread"; }} />
        <CourtDirectory />
        {active ? (
          <>
            <button type="button" onClick={back} className="mb-6 inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground" data-testid="court-back-btn"><ArrowLeft className="h-4 w-4" /> Back to portal</button>
            {packet ? <PacketViewer packet={packet} setPacket={setPacket} downloadHref={`${process.env.REACT_APP_BACKEND_URL}/api/court-dashboard/packets/${active}/pdf`} respondFn={(body) => api.post(`/court-dashboard/packets/${active}/respond`, body)} /> : <p className="text-muted-foreground">Loading packet…</p>}
          </>
        ) : (
          <>
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div><h1 className="text-3xl font-semibold">Court-Referred Cases</h1><p className="mt-1 text-sm text-muted-foreground">Signed in as {user?.email}. Read-only; every opening is logged for the sending professional. Raw parent answers are never shown.</p></div>
              {data?.approved && <Button onClick={() => { setSentCase(null); setShowRefer((v) => !v); }} className="bg-brand-purple hover:bg-brand-purple/90 text-white" data-testid="refer-case-toggle-btn">{showRefer ? "Close" : "Refer Case to Professional"}</Button>}
            </div>
            {data?.approved && showRefer && <div className="mt-6"><ReferCaseForm defaultCourt={user?.profile?.organization} initialSent={sentCase} onCreated={(info) => { setSentCase(info); load(); }} /></div>}

            {data?.approved && refs && (
              refs.length === 0 ? (
                <div className="mt-8 grid gap-6 lg:grid-cols-2" data-testid="court-empty-state">
                  <HowItWorks />
                  <PortalCard title="Refer your first case"><ReferCaseForm defaultCourt={user?.profile?.organization} onCreated={(info) => { setSentCase(info); setShowRefer(true); load(); }} /></PortalCard>
                </div>
              ) : (
                <div className="mt-8 grid gap-6 lg:grid-cols-[320px_1fr]" data-testid="court-portal-grid">
                  <aside><CaseSidebar refs={refs} selectedId={selected} onSelect={setSelected} search={search} setSearch={setSearch} /></aside>
                  {current ? <CaseDetail x={current} onHearingSaved={onHearingSaved} onRefresh={load} /> : <p className="text-sm text-muted-foreground">Select a case.</p>}
                </div>
              )
            )}

            <h2 className="mt-12 text-lg font-semibold" data-testid="court-packets-heading">Court Packets addressed to you</h2>
            <PacketsList data={data} email={user?.email} onOpen={open} />
            <p className="mt-10 text-xs text-muted-foreground">Received a packet link with an access code instead? You can still open it directly from the email. <Link to="/methodology" className="text-primary hover:underline">About the Align methodology</Link>.</p>
          </>
        )}
      </main>
    </div>
  );
}
