import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { ArrowLeft, ArrowRight, Download } from "lucide-react";
import api, { formatApiError } from "@/lib/api";
import { BrandLogo } from "@/components/Brand";
import { ConfidentialityNotice } from "@/components/ConfidentialityNotice";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { WellnessTemplatePicker } from "@/components/WellnessTemplatePicker";

export default function JointAssessment() {
  const { id } = useParams();
  const [config, setConfig] = useState(null);
  const [detail, setDetail] = useState(null);
  const [answers, setAnswers] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [link, setLink] = useState(null);
  const [linkCode, setLinkCode] = useState("");
  const [foundationText, setFoundationText] = useState("");
  const [includeFoundation, setIncludeFoundation] = useState(false);
  const [useImport, setUseImport] = useState(false);
  const navigate = useNavigate();

  const useAppStatement = () => {
    setFoundationText(detail.my_foundation_import.content);
    setUseImport(true);
    setIncludeFoundation(false);
    toast.success("Loaded. It stays private until you tick “Include” below.");
  };

  useEffect(() => {
    api.get("/external/link").then((r) => setLink(r.data)).catch(() => setLink({ linked: false }));
  }, []);

  const doLink = async () => {
    setBusy(true);
    try {
      const { data } = await api.post("/external/link", { code: linkCode, report_id: id });
      setLink({ linked: true, external_email: data.external_email });
      toast.success("Accounts linked");
    } catch (e) {
      toast.error(formatApiError(e));
    } finally {
      setBusy(false);
    }
  };

  const doImport = async () => {
    setBusy(true);
    try {
      await api.post(`/joint/reports/${id}/import`);
      toast.success("Assessment imported — your side is complete.");
      navigate(`/joint/${id}`);
    } catch (e) {
      toast.error(formatApiError(e));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    Promise.all([api.get("/joint/config"), api.get(`/joint/reports/${id}`)])
      .then(([c, d]) => {
        setConfig(c.data);
        setDetail(d.data);
        if (d.data.kind === "foundation") navigate(`/foundation?case=${id}`, { replace: true });
        if (d.data.my_answers) {
          navigate(`/joint/${id}`, { replace: true });
        } else if (d.data.my_role && d.data.safety_step_satisfied === false) {
          navigate("/start-with-safety", { replace: true });
        } else if (!d.data.my_role || !d.data.participants[d.data.my_role]?.accepted) {
          setError("Only invited parents can complete this assessment.");
        }
      })
      .catch((e) => setError(formatApiError(e)));
  }, [id, navigate]);

  const questionList = detail?.kind === "agreement" ? config?.agreement_areas || [] : config?.questions || [];
  const answered = questionList.filter((q) => (answers[q.key] || "").trim()).length;
  const total = questionList.length;
  // Progress as counts only (never draft content) so the professional can see percent done in Court Orders.
  useEffect(() => {
    if (!detail?.my_role || !total || detail.participants?.[detail.my_role]?.completed) return undefined;
    const t = setTimeout(() => { api.put(`/joint/reports/${id}/progress`, { answered, total }).catch(() => {}); }, 1500);
    return () => clearTimeout(t);
  }, [answered, total, id, detail?.my_role]); // eslint-disable-line react-hooks/exhaustive-deps

  const applyWellnessTemplate = (t, section) => {
    setAnswers((prev) => {
      const next = { ...prev, [section.key]: [prev[section.key] || "", t.agreement.main].filter((x) => x.trim()).join("\n\n") };
      section.follow_ups.forEach((f) => { const short = f.key.split("__")[1]; if (!(prev[f.key] || "").trim() && t.agreement[short]) next[f.key] = t.agreement[short]; });
      return next;
    });
    toast.success(`“${t.title}” added — edit it to say exactly what you propose.`);
  };

  const submit = async () => {
    setBusy(true);
    try {
      const fromImport = useImport && detail.my_foundation_import && foundationText === detail.my_foundation_import.content;
      await api.put(`/joint/reports/${id}/responses`, { answers, foundation: includeFoundation && foundationText.trim() ? [fromImport ? { use_import: true } : { title: "Foundation Statement", content: foundationText }] : [] });
      toast.success("Your responses are saved — they remain private until both parents finish.");
      navigate(`/joint/${id}`);
    } catch (e) {
      toast.error(formatApiError(e));
      if (e?.response?.status === 409 && e.response.data?.detail?.code === "notice_ack_required") navigate(`/joint/${id}`);
    } finally {
      setBusy(false);
    }
  };

  if (error) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center px-6" data-testid="joint-assess-error">
        <div className="max-w-md text-center">
          <p className="text-lg font-medium">{error}</p>
          <Link to="/dashboard" className="inline-block mt-6">
            <Button variant="outline" data-testid="joint-assess-error-back-btn">Back to dashboard</Button>
          </Link>
        </div>
      </div>
    );
  }

  if (!config || !detail) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center" data-testid="joint-assess-loading">
        <p className="text-muted-foreground text-sm">Loading…</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background" data-testid="joint-assessment-page">
      <header className="bg-white border-b border-border">
        <div className="max-w-3xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/dashboard" className="flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground" data-testid="assess-back-link">
            <ArrowLeft className="h-4 w-4" /> Dashboard
          </Link>
          <BrandLogo size="text-xl" />
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-6 py-10">
        <p className="text-xs uppercase tracking-widest text-accent font-semibold" data-testid="assess-subject">{detail.subject_label}</p>
        <h1 className="text-4xl font-semibold mt-1 mb-2" data-testid="assess-heading">{detail.kind === "agreement" ? "Your Proposed Agreement Terms" : "Your Independent Reflection"}</h1>
        <p className="text-muted-foreground mb-2">
          Regarding <strong>{detail.child_name}</strong>. {detail.kind === "agreement" ? "For each of the 11 sections, propose an arrangement, then answer the short follow-ups so the agreement is specific rather than general. The other parent does the same independently and never sees your answers." : "Answer honestly — the other parent cannot see your answers."}
        </p>
        <p className="text-sm text-muted-foreground mb-8" data-testid="assess-progress">{answered} of {total} answered</p>

        {detail.is_safety && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-5 mb-8" data-testid="safety-confidentiality">
            <p className="font-semibold text-red-800">Confidentiality</p>
            <p className="text-sm text-red-800/80 mt-1">
              Your responses will not be shared between the parties. This report is prepared for review
              with a third-party mediator{detail.professional_name ? ` (${detail.professional_name})` : ""}.
              Only the completed comparison is provided to the mediator.
            </p>
          </div>
        )}

        <div className="bg-secondary/50 border border-border rounded-lg p-5 mb-8" data-testid="import-card">
          <p className="font-semibold">Already completed an assessment on sacoparentsapp.online?</p>
          <p className="text-sm text-muted-foreground mt-1 mb-4">
            Import it instead of answering these questions again. Your imported material is used as-is for the comparison.
          </p>
          {link === null ? null : link.linked ? (
            <div className="flex items-center gap-3 flex-wrap">
              <span className="text-sm text-muted-foreground" data-testid="linked-email">Linked: {link.external_email}</span>
              <Button onClick={doImport} disabled={busy} className="gap-2" data-testid="import-assessment-btn">
                <Download className="h-4 w-4" /> {busy ? "Importing…" : "Import My Assessment"}
              </Button>
            </div>
          ) : (
            <div className="flex gap-2 max-w-lg items-center">
              <Input
                value={linkCode}
                onChange={(e) => setLinkCode(e.target.value.toUpperCase())}
                placeholder="Link code from sacoparentsapp.online"
                className="h-11 uppercase tracking-widest"
                data-testid="link-code-input"
              />
              <Button variant="outline" onClick={doLink} disabled={!linkCode.trim() || busy} className="h-11" data-testid="link-accounts-btn">
                Link Accounts
              </Button>
            </div>
          )}
        </div>

        {(() => { const target = detail.kind === "agreement" ? "agreement" : "joint report"; return (
          <div className="bg-white border-2 border-brand-green rounded-lg p-5 mb-8" data-testid="foundation-card">
            <p className="font-semibold text-brand-green">Foundation Statement (optional)</p>
            <p className="text-sm text-muted-foreground mt-1 mb-3">In your own words: what matters most to you for {detail.child_name}, and what you hope this {detail.kind === "agreement" ? "agreement" : "process"} achieves. Private until you choose to include it below.</p>
            {detail.my_foundation_import && (
              <div className="mb-3 rounded-md border border-brand-purple/30 bg-[#f3edfb] p-3 text-sm flex flex-wrap items-center justify-between gap-2" data-testid="foundation-import-notice">
                <span>Your Foundation Statement from the SA CoParents app arrived{detail.my_foundation_import.received_at ? ` on ${detail.my_foundation_import.received_at.slice(0, 10)}` : ""}. <strong>Nobody in Align can see it until you include it.</strong></span>
                <Button size="sm" variant="outline" onClick={useAppStatement} data-testid="foundation-import-use-btn">Use this statement</Button>
              </div>
            )}
            <Textarea className="min-h-[110px]" value={foundationText} onChange={(e) => setFoundationText(e.target.value)} data-testid="foundation-text" />
            <label className="mt-3 flex items-start gap-2 text-sm" data-testid="foundation-include-label">
              <input type="checkbox" className="mt-1 h-4 w-4 accent-[#3D1A78]" checked={includeFoundation} onChange={(e) => setIncludeFoundation(e.target.checked)} data-testid="foundation-include-checkbox" />
              <span>Include my Foundation Statement in the {target}. <strong>If you include it, your co-parent will see it in the {target}.</strong> The professional on your case can also read it there.</span>
            </label>
          </div>
        ); })()}

        <div className="space-y-6">
          {detail.kind === "agreement" && (config?.agreement_sections || []).length > 0 ? (config.agreement_sections.map((s) => (
            <div key={s.key} className="bg-white border border-border rounded-lg p-6" data-testid={`assess-question-${s.key}`}>
              <p className="text-xs uppercase tracking-widest text-accent font-semibold mb-1">{s.num}. {s.label}</p>
              <p className="text-xs text-muted-foreground mb-2"><span className="font-semibold">Shared goal:</span> {s.goal}</p>
              <Label htmlFor={`q-${s.key}`} className="font-medium">{s.question}</Label>
              <Textarea id={`q-${s.key}`} className="mt-3 min-h-[90px]" value={answers[s.key] || ""} onChange={(e) => setAnswers((prev) => ({ ...prev, [s.key]: e.target.value }))} data-testid={`assess-answer-${s.key}`} />
              {s.key === "wellness_tech" && <WellnessTemplatePicker testIdPrefix="assess-wellness-template" onPick={(t) => applyWellnessTemplate(t, s)} />}
              {(answers[s.key] || "").trim() && (
                <div className="mt-4 rounded-md border border-brand-purple/20 bg-brand-purple/5 p-4 space-y-3" data-testid={`assess-followups-${s.key}`}>
                  <p className="text-xs font-semibold text-brand-purple">Make it specific — a few follow-ups so the agreement says exactly what each parent will do:</p>
                  {s.follow_ups.map((f) => (
                    <div key={f.key}>
                      <Label htmlFor={`q-${f.key}`} className="text-sm font-normal">{f.prompt}</Label>
                      <Input id={`q-${f.key}`} className="mt-1 h-9" value={answers[f.key] || ""} onChange={(e) => setAnswers((prev) => ({ ...prev, [f.key]: e.target.value }))} data-testid={`assess-answer-${f.key}`} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))) : questionList.map((q, i) => (
            <div key={q.key} className="bg-white border border-border rounded-lg p-6" data-testid={`assess-question-${q.key}`}>
              {q.label && <p className="text-xs uppercase tracking-widest text-accent font-semibold mb-1">{q.label}</p>}
              <Label htmlFor={`q-${q.key}`} className="font-medium">{i + 1}. {q.question}</Label>
              <Textarea
                id={`q-${q.key}`}
                className="mt-3 min-h-[90px]"
                value={answers[q.key] || ""}
                onChange={(e) => setAnswers((prev) => ({ ...prev, [q.key]: e.target.value }))}
                data-testid={`assess-answer-${q.key}`}
              />
            </div>
          ))}
        </div>

        <div className="mt-8">
          <ConfidentialityNotice />
        </div>

        <div className="mt-8 flex justify-end">
          <Button size="lg" className="gap-2" disabled={answered < total || busy} onClick={submit} data-testid="assess-submit-btn">
            {busy ? "Saving…" : "Submit My Responses"} <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
        {answered < total && (
          <p className="text-right text-xs text-muted-foreground mt-2" data-testid="assess-required-note">
            Please answer all {total} questions to continue.
          </p>
        )}
      </main>
    </div>
  );
}
